"""
Zero-shot / shared-policy evaluation on the multi-agent competition env.

Every agent runs the same policy. One CSV row is written per agent-episode,
the same records ``scripts/evaluate_competition.py --env ma`` collects (each
agent's final info as it leaves). The scenario stream is the official one:
seed 42 on the first reset, continued thereafter.

Sharding: ``--start S`` replays the generator through scenarios 0..S-1 without
simulating them, so shards ``[0, 250) [250, 500) ...`` run in parallel and
reproduce the sequential stream exactly. In the zoo env the RNG feeds only the
scenario generator; ``--check-shard`` verifies this.

    # hold-course on the base env
    python -m experiments.eval_ma --model hold --episodes 250 --out x.csv
    # a single-agent checkpoint, zero-shot, on its MDP ported per agent
    python -m experiments.eval_ma --config sac_joint_cpa_band25_tanh \\
        --model artifacts/sac_joint_cpa_band25_tanh/checkpoints/ckpt_600000_steps.zip \\
        --start 250 --episodes 250 --out y.csv
    # summarize (any number of shard CSVs, globbed)
    python -m experiments.eval_ma --summarize y_*.csv
    # watch a trained MA policy fly (pygame window, no CSV needed)
    python -m experiments.eval_ma --config sac_ma_af20_ft \\
        --model artifacts/sac_ma_af20_ft/model.zip --episodes 3 --render human
"""

import argparse
import csv
import glob
import os
import time

import numpy as np

SEED = 42
METRICS = [
    "waypoint_reached", "flight_time", "intrusion_events", "intrusion_time",
    "restricted_area_events", "time_in_restricted_area",
    "sector_exit_events", "time_outside_sector", "total_reward",
]
FIELDS = ["episode", "agent"] + METRICS


def make_env(config_key, n_agents, render_mode=None):
    if config_key is None:
        from bluesky_zoo.competition_v0 import CompetitionZooEnv
        return CompetitionZooEnv(n_agents=n_agents, render_mode=render_mode)
    from experiments.configs import get_config
    from experiments.envs.mdps.joint_cpa_ma import JointCpaMissZooEnv
    kw = dict(get_config(config_key).env.env_kwargs)
    return JointCpaMissZooEnv(n_agents=n_agents, render_mode=render_mode, **kw)


def make_policy(model_path):
    """``act(list_of_obs) -> array (n, act_dim)``, batched over agents."""
    if model_path == "hold":
        return lambda obs_list: np.zeros((len(obs_list), 2))
    import torch
    from stable_baselines3 import SAC
    torch.set_num_threads(1)
    model = SAC.load(model_path, device="cpu")
    keys = list(model.observation_space.spaces)

    def act(obs_list):
        batch = {k: np.stack([o[k] for o in obs_list]) for k in keys}
        a, _ = model.predict(batch, deterministic=True)
        return np.asarray(a).reshape(len(obs_list), -1)
    return act


def seek(env, start, seed=SEED):
    """Position the env so the next reset produces scenario ``start`` of ``seed``'s stream."""
    from gymnasium.utils import seeding
    env._np_random, _ = seeding.np_random(seed)
    for _ in range(start):
        env.scenario_generator.generate(env._np_random)


def run(args):
    env = make_env(args.config, args.n_agents, args.render)
    act = make_policy(args.model)
    seek(env, args.start, args.seed)
    out = args.out or os.devnull
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    t0 = time.time()
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for i in range(args.episodes):
            ep = args.start + i
            obs, _ = env.reset()
            while env.agents:
                agents = list(env.agents)
                acts = act([obs[a] for a in agents])
                obs, _, term, trunc, infos = env.step(dict(zip(agents, acts)))
                for a in infos:
                    if term[a] or trunc[a]:
                        w.writerow({"episode": ep, "agent": a,
                                    **{k: infos[a][k] for k in METRICS}})
            fh.flush()
            if (i + 1) % 10 == 0:
                print(f"{i + 1}/{args.episodes} episodes, {time.time() - t0:.0f}s", flush=True)
    env.close()


def check_shard(args):
    """Scenario ``k`` reached by seeking equals the one reached by resetting."""
    env = make_env(None, args.n_agents)
    env.reset(seed=SEED)
    seq = [env.scenario]
    for _ in range(4):
        env.reset()
        seq.append(env.scenario)
    for k in range(5):
        seek(env, k)
        env.reset()
        a = [(s.start, s.goal) for s in env.scenario.agents]
        b = [(s.start, s.goal) for s in seq[k].agents]
        assert a == b, f"shard seek mismatch at scenario {k}"
    print("shard seek reproduces the sequential stream (5 scenarios)")


def summarize(paths):
    rows = []
    for p in sorted({q for pat in paths for q in glob.glob(pat)}):
        with open(p) as fh:
            rows += list(csv.DictReader(fh))
    if not rows:
        raise SystemExit("no rows")
    col = {k: np.array([float(r[k]) for r in rows]) for k in METRICS}
    clean = ((col["waypoint_reached"] == 1) & (col["time_in_restricted_area"] == 0)
             & (col["time_outside_sector"] == 0))
    eps = sorted({int(r["episode"]) for r in rows})
    print(f"{len(rows)} agent-episodes over {len(eps)} episodes "
          f"(episodes {eps[0]}..{eps[-1]})")
    print(f"  goal            {100 * col['waypoint_reached'].mean():6.2f} %")
    print(f"  clean goal      {100 * clean.mean():6.2f} %")
    for k in METRICS[1:-1]:
        v = col[k]
        print(f"  {k:24s} {v.mean():8.3f}  (sem {v.std(ddof=1) / np.sqrt(len(v)):.3f})")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default=None,
                   help="config whose env_kwargs define the MDP (omit for hold on the base env)")
    p.add_argument("--model", default="hold", help="checkpoint .zip, or 'hold'")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--episodes", type=int, default=100)
    p.add_argument("--n-agents", type=int, default=10)
    p.add_argument("--seed", type=int, default=SEED,
                   help="scenario stream; 42 is the official one, use 43 for model selection")
    p.add_argument("--out", default=None)
    p.add_argument("--render", default=None, choices=["human"],
                   help="watch the rollout in a pygame window (--out then optional)")
    p.add_argument("--summarize", nargs="+", default=None, metavar="CSV")
    p.add_argument("--check-shard", action="store_true")
    args = p.parse_args()
    if args.summarize:
        return summarize(args.summarize)
    if args.check_shard:
        return check_shard(args)
    if args.model != "hold" and args.config is None:
        raise SystemExit("--config is required with a model checkpoint")
    if not args.out and not args.render:
        raise SystemExit("--out is required (unless --render)")
    run(args)


if __name__ == "__main__":
    main()
