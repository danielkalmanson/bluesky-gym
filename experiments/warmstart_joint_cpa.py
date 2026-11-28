"""
Warm start for ``sac_joint_cpa_warm``: graft the heading-only ``sac_nav_arcs``
policy onto the joint heading + speed ``JointCpaEnv`` MDP, then recalibrate its
critics on the joint reward before any actor update.

Examples (from the repo root):
    python -m experiments.warmstart_joint_cpa                   # convert + warmup
    python -m experiments.warmstart_joint_cpa --warmup-steps 0  # convert only
    python -m experiments.train --config sac_joint_cpa_warm \\
        --resume artifacts/sac_joint_cpa_warm_init --timesteps 500000

What it does
------------
1. **Convert.** Builds the SAC model ``train.py`` would build for
   ``sac_joint_cpa_warm`` (same trainer, same hyperparameters, asserted equal to
   the arcs zip's) and copies the arcs weights in:

   - *Inputs by key name.* ``CombinedExtractor`` concatenates the Dict keys in
     the observation space's (sorted) order, so ``intruder_*`` lands between
     ``inside_sector`` and ``obstacle_*`` and every later key shifts. Each
     first-layer column block is copied under its key; the four new keys'
     columns are zero, so they contribute nothing until trained.
   - *Actor head.* ``mu``/``log_std`` grow 1 -> 2 outputs. Heading row copied;
     speed ``mu`` row and bias zero (action tanh(0) = 0, hold speed); speed
     ``log_std`` weights zero, bias ``--speed-log-std`` (state-independent
     initial exploration).
   - *Critics.* ``qf0``/``qf1`` and both targets: feature columns by key, the
     heading-action column copied, the speed-action column zero (Q starts
     speed-blind). Targets come from arcs' targets, not its online critics.
   - *Entropy.* ``log_ent_coef`` carried over; ``target_entropy`` stays SB3
     "auto" = -dim(A) = -2. Actor, critic and entropy optimizers start fresh.
2. **Check** open-loop equivalence on real ``JointCpaEnv`` states: the deterministic
   heading equals the arcs model's on the 17-key sub-observation, speed is 0.
3. **Warm up the critics.** Collects ``--warmup-steps`` transitions with the
   converted actor *frozen* and *stochastic* into the replay buffer, plus a
   disjoint held-out set, then runs ``--critic-steps`` SAC critic updates
   (identical loss, target and Polyak update to ``SAC.train``) with the actor
   and entropy coefficient untouched. Held-out TD error and Q-vs-Monte-Carlo
   bias are reported before, during and after.

   **Keep the warmup short (default 4k updates).** With the actor frozen,
   nothing offsets clipped double-Q's underestimation, so Q falls without
   limit: held-out Q-minus-MC goes +14 (inherited) -> ~0 at 2-4k -> -56 at
   20k -> -96 at 100k, below the -44 the from-scratch ``sac_joint_cpa``
   critic settles at. With a mean-of-twins target (``--target-mode mean``, a
   diagnostic) the level holds at +6, which isolates the min as the cause.
   4k is in the zero-crossing band and is what the 10k-step probes tested;
   see experiments/handoffs/joint-cpa-warmstart.md.
4. **Save** ``<out>/model.zip`` + ``<out>/model_replay_buffer.pkl`` (what
   ``BaseTrainer.resume`` loads) and ``<out>/warmstart.json`` (every decision and
   number), with ``num_timesteps = 0`` so checkpoint names count warm-run steps.

Seeds: warmup episodes start from ``--seed`` (default 1000) and the held-out set
from ``--seed + 1000``, both disjoint from seed 42 (official reporting) and 43
(checkpoint selection). One BlueSky env per process, as always.
"""

import argparse
import collections
import copy
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as F
from stable_baselines3 import SAC
from stable_baselines3.common.preprocessing import get_flattened_obs_dim
from stable_baselines3.common.utils import obs_as_tensor, polyak_update

from experiments.configs import get_config
from experiments.trainers.registry import get_trainer

SOURCE_MODEL = "artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip"
TARGET_CONFIG = "sac_joint_cpa_warm"
REFERENCE_CONFIG = "sac_joint_cpa"     # the from-scratch run this must match
DEFAULT_OUT = "artifacts/sac_joint_cpa_warm_init"

# Initial pre-tanh std of the speed action: 0.5 (see experiments/handoffs/
# joint-cpa-warmstart.md for the sweep behind it). ~2x arcs' median heading std.
SPEED_LOG_STD = float(np.log(0.5))

# Hyperparameters that must agree between the arcs zip and the new model.
HPARAMS = ("learning_rate", "buffer_size", "batch_size", "gamma", "tau",
           "learning_starts", "gradient_steps", "target_update_interval",
           "ent_coef", "use_sde", "policy_kwargs")


# --------------------------------------------------------------------- layout
def feature_slices(extractor, obs_space):
    """``{key: slice}`` of each key's block in ``CombinedExtractor``'s output.

    Read off the extractor's own iteration order rather than assumed sorted, so
    this stays right whatever order the Dict space ends up in.
    """
    out, i = {}, 0
    for key in extractor.extractors.keys():
        n = get_flattened_obs_dim(obs_space.spaces[key])
        out[key] = slice(i, i + n)
        i += n
    return out, i


def _graft_columns(dst_w, src_w, dst_sl, src_sl, dst_extra=(), src_extra=()):
    """Zero ``dst_w``, then copy ``src_w``'s column blocks across by key name.

    ``dst_extra`` / ``src_extra`` are lists of single column indices to copy
    pairwise after the features (the critic's action inputs).
    """
    dst_w.zero_()
    for key, s in src_sl.items():
        d = dst_sl[key]
        assert d.stop - d.start == s.stop - s.start, key
        dst_w[:, d] = src_w[:, s]
    for d, s in zip(dst_extra, src_extra):
        dst_w[:, d] = src_w[:, s]


def check_spaces(src, dst):
    """The 17 shared keys must be the same Box in both observation spaces."""
    shared = set(src.observation_space.spaces)
    new = sorted(set(dst.observation_space.spaces) - shared)
    assert shared <= set(dst.observation_space.spaces), "arcs keys missing from joint obs"
    for k in shared:
        a, b = src.observation_space.spaces[k], dst.observation_space.spaces[k]
        assert a.shape == b.shape and np.array_equal(a.low, b.low) \
            and np.array_equal(a.high, b.high), f"obs key {k} differs"
    assert src.action_space.shape == (1,) and dst.action_space.shape == (2,)
    return sorted(shared), new


def check_hparams(src, dst):
    diffs = {}
    for k in HPARAMS:
        a, b = getattr(src, k), getattr(dst, k)
        if a != b:
            diffs[k] = (a, b)
    if (src.train_freq.frequency, src.train_freq.unit) != (dst.train_freq.frequency, dst.train_freq.unit):
        diffs["train_freq"] = (src.train_freq, dst.train_freq)
    assert not diffs, f"hyperparameters differ from the arcs zip: {diffs}"
    # same net architecture: every non-input layer has the same shape
    for name, p in src.policy.state_dict().items():
        q = dst.policy.state_dict()[name]
        if not (name.endswith("0.weight") or ".mu." in name or ".log_std." in name):
            assert p.shape == q.shape, f"layer {name}: {p.shape} vs {q.shape}"


# -------------------------------------------------------------------- convert
@torch.no_grad()
def convert(src, dst, speed_log_std=SPEED_LOG_STD):
    """Copy ``src`` (arcs, 1-D action) into ``dst`` (joint, 2-D) in place."""
    check_hparams(src, dst)
    shared, new = check_spaces(src, dst)
    s_pol, d_pol = src.policy, dst.policy

    s_sl, s_nf = feature_slices(s_pol.actor.features_extractor, src.observation_space)
    d_sl, d_nf = feature_slices(d_pol.actor.features_extractor, dst.observation_space)
    assert set(s_sl) == set(shared)
    sd_src = s_pol.state_dict()
    sd_dst = d_pol.state_dict()
    done = set()

    def put(name, tensor):
        sd_dst[name].copy_(tensor)
        done.add(name)

    # --- actor
    w = sd_dst["actor.latent_pi.0.weight"].clone()
    _graft_columns(w, sd_src["actor.latent_pi.0.weight"], d_sl, s_sl)
    put("actor.latent_pi.0.weight", w)
    for name in ("actor.latent_pi.0.bias", "actor.latent_pi.2.weight", "actor.latent_pi.2.bias"):
        put(name, sd_src[name])
    for head in ("mu", "log_std"):
        w = torch.zeros_like(sd_dst[f"actor.{head}.weight"])
        w[0] = sd_src[f"actor.{head}.weight"][0]
        b = torch.zeros_like(sd_dst[f"actor.{head}.bias"])
        b[0] = sd_src[f"actor.{head}.bias"][0]
        if head == "log_std":
            b[1] = speed_log_std
        put(f"actor.{head}.weight", w)
        put(f"actor.{head}.bias", b)

    # --- critics and their targets (each from its own counterpart in arcs)
    for net in ("critic", "critic_target"):
        for q in ("qf0", "qf1"):
            p = f"{net}.{q}"
            w = sd_dst[f"{p}.0.weight"].clone()
            # input = [features..., heading, speed]; arcs = [features..., heading]
            _graft_columns(w, sd_src[f"{p}.0.weight"], d_sl, s_sl,
                           dst_extra=[d_nf], src_extra=[s_nf])
            put(f"{p}.0.weight", w)
            for name in (f"{p}.0.bias", f"{p}.2.weight", f"{p}.2.bias",
                         f"{p}.4.weight", f"{p}.4.bias"):
                put(name, sd_src[name])

    missing = set(sd_dst) - done
    assert not missing, f"parameters not initialised from arcs: {sorted(missing)}"
    d_pol.load_state_dict(sd_dst)

    # --- entropy: keep arcs' temperature, SB3-auto target for the 2-D action
    dst.log_ent_coef.data.copy_(src.log_ent_coef.data)
    assert dst.target_entropy == -2.0, dst.target_entropy

    return {
        "shared_keys": shared,
        "new_keys_zero_columns": new,
        "feature_dim": {"arcs": s_nf, "joint": d_nf},
        "column_blocks_joint": {k: [v.start, v.stop] for k, v in d_sl.items()},
        "speed_log_std_bias": speed_log_std,
        "speed_std_init": float(np.exp(speed_log_std)),
        "ent_coef": float(torch.exp(dst.log_ent_coef).item()),
        "target_entropy": dst.target_entropy,
    }


# ------------------------------------------------------------- open-loop check
def _batch(obs_list, keys):
    return {k: np.stack([o[k] for o in obs_list]) for k in keys}


@torch.no_grad()
def open_loop_check(src, dst, obs_list):
    """Deterministic actions of ``dst`` on joint obs vs ``src`` on the 17-key subset."""
    keys_src = list(src.observation_space.spaces)
    keys_dst = list(dst.observation_space.spaces)
    a_src, _ = src.predict(_batch(obs_list, keys_src), deterministic=True)
    a_dst, _ = dst.predict(_batch(obs_list, keys_dst), deterministic=True)
    d = np.abs(a_dst[:, 0] - a_src[:, 0])
    # and through the critics, at the arcs action with speed 0
    obs_s = obs_as_tensor(_batch(obs_list, keys_src), src.device)
    obs_d = obs_as_tensor(_batch(obs_list, keys_dst), dst.device)
    act_s = torch.as_tensor(a_src, dtype=torch.float32)
    act_d = torch.cat([act_s, torch.zeros_like(act_s)], dim=1)
    q_s = torch.cat(src.critic(obs_s, act_s), dim=1).numpy()
    q_d = torch.cat(dst.critic(obs_d, act_d), dim=1).numpy()
    return {
        "n_states": len(obs_list),
        "heading_max_abs_diff": float(d.max()),
        "heading_mean_abs_diff": float(d.mean()),
        "speed_max_abs": float(np.abs(a_dst[:, 1]).max()),
        "speed_all_exactly_zero": bool(np.all(a_dst[:, 1] == 0.0)),
        "q_max_abs_diff": float(np.abs(q_d - q_s).max()),
    }


# ----------------------------------------------------------------- collection
class Rollouts:
    """Frozen, stochastic actor in ``model.env``; optionally fills its buffer."""

    def __init__(self, model):
        self.model = model
        self.venv = model.env
        self.base = self.venv.envs[0].unwrapped

    @torch.no_grad()
    def run(self, n_steps, seed, into_buffer, deterministic=False, keep_obs=False):
        import bluesky as bs

        m = self.model
        self.venv.seed(seed)
        obs = self.venv.reset()
        trans = collections.defaultdict(list)
        episodes, ep_id = [], 0
        cas_kt, kept = [], []
        t0 = time.time()
        for t in range(n_steps):
            obs_t = obs_as_tensor(obs, m.device)
            if deterministic:
                act = m.actor(obs_t, deterministic=True)
                logp = torch.zeros(1)
            else:
                act, logp = m.actor.action_log_prob(obs_t)
            act = act.cpu().numpy()
            idx = bs.traf.id2idx(self.base.agent)
            cas_kt.append(float(bs.traf.cas[idx]) * 1.94384)
            if keep_obs:
                kept.append({k: v[0].copy() for k, v in obs.items()})
            new_obs, rew, dones, infos = self.venv.step(act)
            if into_buffer:
                m._last_obs = obs
                m._store_transition(m.replay_buffer, act, new_obs, rew, dones, infos)
            else:
                nxt = copy.deepcopy(new_obs)
                if dones[0]:
                    for k in nxt:
                        nxt[k][0] = infos[0]["terminal_observation"][k]
                trans["obs"].append({k: v[0].copy() for k, v in obs.items()})
                trans["next_obs"].append({k: v[0] for k, v in nxt.items()})
                trans["action"].append(act[0])
                trans["reward"].append(float(rew[0]))
                trans["terminal"].append(bool(dones[0] and not infos[0].get("TimeLimit.truncated", False)))
                trans["timeout"].append(bool(dones[0] and infos[0].get("TimeLimit.truncated", False)))
                trans["logp"].append(float(logp.reshape(-1)[0]))
                trans["episode"].append(ep_id)
            if dones[0]:
                info = infos[0]
                episodes.append({
                    "goal": int(info["waypoint_reached"]),
                    "clean": int(info["waypoint_reached"] == 1
                                 and info["time_in_restricted_area"] == 0
                                 and info["time_outside_sector"] == 0),
                    "flight_time": float(info["flight_time"]),
                    "intrusion_events": float(info["intrusion_events"]),
                    "intrusion_time": float(info["intrusion_time"]),
                    "time_in_restricted_area": float(info["time_in_restricted_area"]),
                    "return": float(info["episode"]["r"]),
                    "length": int(info["episode"]["l"]),
                    "timeout": bool(info.get("TimeLimit.truncated", False)),
                })
                ep_id += 1
            obs = new_obs
            if (t + 1) % 10_000 == 0:
                print(f"  collected {t + 1:,}/{n_steps:,} ({(t + 1) / (time.time() - t0):.0f} steps/s, "
                      f"{len(episodes)} episodes)", flush=True)
        m._last_obs = None
        m._last_original_obs = None
        return {"transitions": dict(trans), "episodes": episodes,
                "cas_kt": np.array(cas_kt), "obs": kept,
                "steps_per_s": n_steps / (time.time() - t0)}


def summarise_episodes(eps, cas_kt=None):
    if not eps:
        return {}
    out = {"n": len(eps)}
    for k in ("goal", "clean", "flight_time", "intrusion_events", "intrusion_time",
              "time_in_restricted_area", "return", "timeout"):
        out[k] = float(np.mean([e[k] for e in eps]))
    if cas_kt is not None and len(cas_kt):
        out["cas_kt_p5_p50_p95"] = [float(x) for x in np.percentile(cas_kt, [5, 50, 95])]
        out["cas_share_at_vmin"] = float(np.mean(cas_kt <= 132.2))
        out["cas_share_at_vmax"] = float(np.mean(cas_kt >= 314.8))
    return out


# --------------------------------------------------------------- critic warmup
def _held_out_tensors(model, tr, gamma):
    keys = list(model.observation_space.spaces)
    obs = obs_as_tensor(_batch(tr["obs"], keys), model.device)
    nxt = obs_as_tensor(_batch(tr["next_obs"], keys), model.device)
    act = torch.as_tensor(np.stack(tr["action"]), dtype=torch.float32)
    rew = torch.as_tensor(tr["reward"], dtype=torch.float32).reshape(-1, 1)
    term = torch.as_tensor(tr["terminal"], dtype=torch.float32).reshape(-1, 1)

    # Soft Monte-Carlo return of the behaviour policy, per state, on episodes that
    # terminated (a timeout's tail is unobserved): G_t = r_t + sum_{k>=1}
    # gamma^k (r_{t+k} - alpha log pi(a_{t+k}|s_{t+k})) -- the quantity Q^pi_soft
    # estimates. alpha is fixed during the warmup, so this target is too.
    alpha = float(torch.exp(model.log_ent_coef).item())
    r = np.asarray(tr["reward"]); lp = np.asarray(tr["logp"])
    ep = np.asarray(tr["episode"]); term_np = np.asarray(tr["terminal"])
    G = np.full(len(r), np.nan)
    for e in np.unique(ep):
        ix = np.where(ep == e)[0]
        if not term_np[ix[-1]]:
            continue
        g_next = 0.0     # soft value of the state after ix[j]
        for j in ix[::-1]:
            G[j] = r[j] + gamma * g_next
            g_next = -alpha * lp[j] + G[j]
    return obs, nxt, act, rew, term, G


@torch.no_grad()
def critic_stats(model, held, n_next_samples=4, seed=0):
    """Held-out critic error: |TD| against SAC's own target (next action sampled
    ``n_next_samples`` times and averaged), twin spread, mean Q, and bias /
    correlation against the soft Monte-Carlo return."""
    obs, nxt, act, rew, term, G = held
    gen_state = torch.get_rng_state()
    torch.manual_seed(seed)
    alpha = torch.exp(model.log_ent_coef)
    tq = torch.zeros_like(rew)
    for _ in range(n_next_samples):
        a2, lp2 = model.actor.action_log_prob(nxt)
        q2 = torch.min(torch.cat(model.critic_target(nxt, a2), dim=1), dim=1, keepdim=True)[0]
        tq += q2 - alpha * lp2.reshape(-1, 1)
    tq /= n_next_samples
    target = rew + (1 - term) * model.gamma * tq
    q = torch.cat(model.critic(obs, act), dim=1)
    torch.set_rng_state(gen_state)
    qmin = torch.min(q, dim=1)[0].numpy()
    td = (q - target).abs().mean(dim=1).numpy()
    ok = ~np.isnan(G)
    return {
        "td_abs_mean": float(td.mean()),
        "td_abs_median": float(np.median(td)),
        "critic_loss": float(0.5 * sum(F.mse_loss(q[:, i:i + 1], target) for i in range(q.shape[1]))),
        "twin_spread": float((q[:, 0] - q[:, 1]).abs().mean()),
        "q_mean": float(qmin.mean()),
        "mc_return_mean": float(np.mean(G[ok])),
        "q_minus_mc_mean": float(np.mean(qmin[ok] - G[ok])),
        "q_minus_mc_abs_mean": float(np.mean(np.abs(qmin[ok] - G[ok]))),
        "q_mc_corr": float(np.corrcoef(qmin[ok], G[ok])[0, 1]),
        "n_mc_states": int(ok.sum()),
    }


def critic_warmup(model, n_updates, held, log_every=5_000, target_mode="min"):
    """``SAC.train``'s critic step only; actor and ``log_ent_coef`` untouched.

    ``target_mode="min"`` is SAC's clipped double-Q target, the one training
    uses. ``"mean"`` (average of the twin targets) exists only to diagnose the
    underestimation drift described in the handoff; do not build the init
    with it.
    """
    reduce = {"min": lambda q: torch.min(q, dim=1, keepdim=True)[0],
              "mean": lambda q: q.mean(dim=1, keepdim=True)}[target_mode]
    actor_before = {k: v.clone() for k, v in model.actor.state_dict().items()}
    log_ent_before = model.log_ent_coef.detach().clone()
    model.policy.set_training_mode(True)
    ent_coef = torch.exp(model.log_ent_coef.detach())
    curve = [{"update": 0, "train_loss": None, **critic_stats(model, held)}]
    print(f"  update 0: held-out |TD| {curve[0]['td_abs_mean']:.2f}, "
          f"Q-MC {curve[0]['q_minus_mc_mean']:+.1f}", flush=True)
    losses, t0 = [], time.time()
    for u in range(1, n_updates + 1):
        data = model.replay_buffer.sample(model.batch_size, env=model._vec_normalize_env)
        discounts = data.discounts if data.discounts is not None else model.gamma
        with torch.no_grad():
            a2, lp2 = model.actor.action_log_prob(data.next_observations)
            q2 = torch.cat(model.critic_target(data.next_observations, a2), dim=1)
            q2 = reduce(q2) - ent_coef * lp2.reshape(-1, 1)
            target = data.rewards + (1 - data.dones) * discounts * q2
        qs = model.critic(data.observations, data.actions)
        loss = 0.5 * sum(F.mse_loss(q, target) for q in qs)
        model.critic.optimizer.zero_grad()
        loss.backward()
        model.critic.optimizer.step()
        losses.append(loss.item())
        if u % model.target_update_interval == 0:
            polyak_update(model.critic.parameters(), model.critic_target.parameters(), model.tau)
            polyak_update(model.batch_norm_stats, model.batch_norm_stats_target, 1.0)
        if u % log_every == 0 or u == n_updates:
            model.policy.set_training_mode(False)
            row = {"update": u, "train_loss": float(np.mean(losses[-log_every:])),
                   **critic_stats(model, held)}
            model.policy.set_training_mode(True)
            curve.append(row)
            print(f"  update {u:,}: train loss {row['train_loss']:.2f}, held-out |TD| "
                  f"{row['td_abs_mean']:.2f}, spread {row['twin_spread']:.2f}, Q {row['q_mean']:+.1f}, "
                  f"Q-MC {row['q_minus_mc_mean']:+.1f} (|.| {row['q_minus_mc_abs_mean']:.1f}, "
                  f"r {row['q_mc_corr']:.3f}), {u / (time.time() - t0):.0f} upd/s", flush=True)
    model.policy.set_training_mode(False)

    for k, v in model.actor.state_dict().items():
        assert torch.equal(v, actor_before[k]), f"actor parameter {k} moved during warmup"
    assert torch.equal(model.log_ent_coef.detach(), log_ent_before), "ent coef moved"
    return curve


# ----------------------------------------------------------------------- main
def parse_args():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--source", default=SOURCE_MODEL, help="arcs model .zip")
    p.add_argument("--out", default=DEFAULT_OUT)
    p.add_argument("--speed-log-std", type=float, default=SPEED_LOG_STD)
    p.add_argument("--check-steps", type=int, default=5_000,
                   help="env steps of real JointCpaEnv states for the open-loop check")
    p.add_argument("--warmup-steps", type=int, default=100_000,
                   help="frozen-actor transitions into the replay buffer (0: convert only)")
    p.add_argument("--heldout-steps", type=int, default=6_000)
    p.add_argument("--critic-steps", type=int, default=4_000,
                   help="critic-only updates; see the handoff for why 4k and not more")
    p.add_argument("--log-every", type=int, default=1_000,
                   help="held-out critic evaluation interval, in updates")
    p.add_argument("--buffer", default=None,
                   help="reuse a saved warmup replay buffer instead of collecting one")
    p.add_argument("--target-mode", choices=("min", "mean"), default="min",
                   help="diagnostic only: 'mean' replaces the clipped double-Q target")
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--threads", type=int, default=2)
    return p.parse_args()


def main():
    args = parse_args()
    torch.set_num_threads(args.threads)
    os.makedirs(args.out, exist_ok=True)
    report = {"args": vars(args), "source": args.source, "target_config": TARGET_CONFIG}

    cfg = get_config(TARGET_CONFIG)
    ref = get_config(REFERENCE_CONFIG)
    assert repr(cfg.env) == repr(ref.env), "env differs from sac_joint_cpa"
    assert cfg.training.algo_kwargs == ref.training.algo_kwargs
    assert cfg.training.learning_rate == ref.training.learning_rate
    assert cfg.policy == ref.policy and cfg.training.seed == ref.training.seed

    trainer = get_trainer(cfg)
    env = trainer._make_training_env()
    dst = trainer.create_model(env)        # exactly what train.py builds
    src = SAC.load(args.source, device=dst.device)
    report["conversion"] = convert(src, dst, args.speed_log_std)
    print("converted:", json.dumps({k: v for k, v in report["conversion"].items()
                                    if k != "column_blocks_joint"}))

    roll = Rollouts(dst)

    # -- open-loop equivalence on real JointCpaEnv states (deterministic rollout)
    print(f"open-loop check on {args.check_steps:,} states …", flush=True)
    chk = roll.run(args.check_steps, seed=args.seed + 2000, into_buffer=False,
                   deterministic=True, keep_obs=True)
    report["open_loop"] = open_loop_check(src, dst, chk["obs"])
    report["open_loop"]["deterministic_rollout"] = summarise_episodes(chk["episodes"], chk["cas_kt"])
    print("open-loop:", json.dumps(report["open_loop"]), flush=True)
    assert report["open_loop"]["heading_max_abs_diff"] < 1e-5
    assert report["open_loop"]["speed_all_exactly_zero"]

    if args.warmup_steps > 0 and args.buffer:
        dst.load_replay_buffer(args.buffer)
        report["warmup_collection"] = {"reused_buffer": args.buffer,
                                       "size": int(dst.replay_buffer.size())}
        print(f"reusing {dst.replay_buffer.size():,} transitions from {args.buffer}", flush=True)
    elif args.warmup_steps > 0:
        print(f"collecting {args.warmup_steps:,} warmup transitions (frozen stochastic actor) …", flush=True)
        col = roll.run(args.warmup_steps, seed=args.seed, into_buffer=True)
        report["warmup_collection"] = {"steps": args.warmup_steps,
                                       "steps_per_s": col["steps_per_s"],
                                       **summarise_episodes(col["episodes"], col["cas_kt"])}
        print("warmup episodes:", json.dumps(report["warmup_collection"]), flush=True)
    if args.warmup_steps > 0:
        print(f"collecting {args.heldout_steps:,} held-out transitions …", flush=True)
        ho = roll.run(args.heldout_steps, seed=args.seed + 1000, into_buffer=False)
        report["heldout_collection"] = summarise_episodes(ho["episodes"], ho["cas_kt"])
        held = _held_out_tensors(dst, ho["transitions"], dst.gamma)

        print(f"critic-only warmup, {args.critic_steps:,} updates …", flush=True)
        report["critic_curve"] = critic_warmup(dst, args.critic_steps, held,
                                               log_every=args.log_every,
                                               target_mode=args.target_mode)
        report["critic_before"] = report["critic_curve"][0]
        report["critic_after"] = report["critic_curve"][-1]

    # -- leave the model in "fresh run" state: steps count from 0
    dst.num_timesteps = 0
    dst._n_updates = 0
    dst._episode_num = 0
    dst.ep_info_buffer = None          # learn() rebuilds these when None
    dst.ep_success_buffer = None
    dst._last_obs = None
    dst._last_original_obs = None

    path = os.path.join(args.out, "model")
    dst.save(path)
    if args.warmup_steps > 0:
        dst.save_replay_buffer(f"{path}_replay_buffer.pkl")
        report["replay_buffer_size"] = int(dst.replay_buffer.size())

    # -- the saved file must reproduce the check (catches save/load surprises)
    re = SAC.load(path, device="cpu")
    again = open_loop_check(src, re, chk["obs"])
    assert again["heading_max_abs_diff"] < 1e-5 and again["speed_all_exactly_zero"]
    report["reloaded_open_loop"] = again
    report["saved"] = {"model": f"{path}.zip", "num_timesteps": re.num_timesteps,
                       "ent_coef": float(torch.exp(re.log_ent_coef).item()),
                       "target_entropy": re.target_entropy}
    with open(os.path.join(args.out, "warmstart.json"), "w") as fh:
        json.dump(report, fh, indent=2, default=repr)
    env.close()
    print(f"saved {path}.zip (+ replay buffer, warmstart.json)")


if __name__ == "__main__":
    main()
