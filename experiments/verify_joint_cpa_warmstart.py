"""
Closed-loop check of the ``sac_joint_cpa_warm`` init against ``sac_nav_arcs``.

The warm-start init is built so that, on every state, its deterministic heading
equals the arcs policy's and its speed action is exactly 0
(``experiments/warmstart_joint_cpa.py`` checks that open-loop). The two are
still not the same *system*: the joint env issues ``SPD <current CAS>`` every
decision where ``NavArcsEnv`` issues no speed command at all. This script flies
both on the same seeded scenarios and compares scored metrics and trajectories.

One model and one BlueSky env per process, so it runs once per side and then
compares the traces:

    python -m experiments.verify_joint_cpa_warmstart run --side arcs  --out /tmp/arcs.npz
    python -m experiments.verify_joint_cpa_warmstart run --side joint --out /tmp/joint.npz
    python -m experiments.verify_joint_cpa_warmstart run --side joint --no-spd --out /tmp/joint_nospd.npz
    python -m experiments.verify_joint_cpa_warmstart compare /tmp/arcs.npz /tmp/joint.npz

``--no-spd`` makes the joint env skip its SPD command (patched in this process
only; the env source is untouched), isolating the command's effect: if
``joint --no-spd`` matches arcs exactly, any arcs/joint difference is the SPD.
"""

import argparse
import json

import numpy as np

from experiments.configs import get_config
from experiments.envs.factory import make_single_agent_env

SIDES = {
    "arcs": ("sac_nav_arcs", "artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip"),
    "joint": ("sac_joint_cpa_warm", "artifacts/sac_joint_cpa_warm_init/model.zip"),
}
METRICS = ("waypoint_reached", "flight_time", "intrusion_events", "intrusion_time",
           "restricted_area_events", "time_in_restricted_area",
           "sector_exit_events", "time_outside_sector")


def run(side, model_path, episodes, seed, out, no_spd):
    import bluesky as bs
    from stable_baselines3 import SAC

    cfg_name, default_model = SIDES[side]
    env = make_single_agent_env(get_config(cfg_name).env)
    model = SAC.load(model_path or default_model, env=env, device="cpu")
    if no_spd:
        assert side == "joint"
        env.unwrapped.speed_action.execute = lambda ac_id, action: None

    base = env.unwrapped
    rows, trace = [], []
    for ep in range(episodes):
        obs, _ = env.reset(seed=seed if ep == 0 else None)
        done = truncated = False
        k = 0
        while not (done or truncated):
            action, _ = model.predict(obs, deterministic=True)
            i = bs.traf.id2idx(base.agent)
            trace.append((ep, k, bs.traf.lat[i], bs.traf.lon[i], bs.traf.hdg[i],
                          bs.traf.cas[i] * 1.94384, bs.traf.tas[i], bs.traf.selspd[i],
                          float(action[0]), float(action[1]) if len(action) > 1 else np.nan))
            obs, _, done, truncated, info = env.step(action)
            k += 1
        rows.append([info[m] for m in METRICS])
        print(f"ep {ep}: " + " ".join(f"{m}={info[m]:.4g}" for m in METRICS), flush=True)
    env.close()
    np.savez(out, metrics=np.array(rows, dtype=float), trace=np.array(trace, dtype=float),
             side=side, no_spd=no_spd)


def _km(lat1, lon1, lat2, lon2):
    """Flat-earth distance, fine for the metre-scale differences compared here."""
    dn = (lat2 - lat1) * 111.195
    de = (lon2 - lon1) * 111.195 * np.cos(np.radians(lat1))
    return np.hypot(dn, de)


def compare(a_path, b_path):
    A, B = np.load(a_path), np.load(b_path)
    ma, mb = A["metrics"], B["metrics"]
    n = min(len(ma), len(mb))
    ma, mb = ma[:n], mb[:n]
    out = {"episodes": n, "a": str(A["side"]) + (" no-SPD" if A["no_spd"] else ""),
           "b": str(B["side"]) + (" no-SPD" if B["no_spd"] else "")}
    same = np.all(ma == mb, axis=1)
    out["episodes_all_metrics_identical"] = int(same.sum())
    out["mean_a"] = dict(zip(METRICS, ma.mean(0).round(4).tolist()))
    out["mean_b"] = dict(zip(METRICS, mb.mean(0).round(4).tolist()))
    out["max_abs_metric_diff"] = dict(zip(METRICS, np.abs(ma - mb).max(0).round(4).tolist()))
    clean = lambda m: (m[:, 0] == 1) & (m[:, 5] == 0) & (m[:, 7] == 0)
    out["clean_a"], out["clean_b"] = float(clean(ma).mean()), float(clean(mb).mean())

    ta, tb = A["trace"], B["trace"]
    per_ep = []
    for ep in range(n):
        xa, xb = ta[ta[:, 0] == ep], tb[tb[:, 0] == ep]
        k = min(len(xa), len(xb))
        xa, xb = xa[:k], xb[:k]
        d = _km(xa[:, 2], xa[:, 3], xb[:, 2], xb[:, 3]) * 1000.0
        first = int(np.argmax(d > 1.0)) if np.any(d > 1.0) else -1
        per_ep.append({
            "ep": ep, "steps_a": int((ta[:, 0] == ep).sum()), "steps_b": int((tb[:, 0] == ep).sum()),
            "max_pos_diff_m": float(d.max()), "pos_diff_m_at_50": float(d[min(50, k - 1)]),
            "first_step_diff_gt_1m": first,
            "max_cas_diff_kt": float(np.abs(xa[:, 5] - xb[:, 5]).max()),
            "max_heading_action_diff": float(np.abs(xa[:, 8] - xb[:, 8]).max()),
            "metrics_identical": bool(same[ep]),
        })
    out["per_episode"] = per_ep
    dd = np.array([p["max_pos_diff_m"] for p in per_ep])
    out["max_pos_diff_m_median_max"] = [float(np.median(dd)), float(dd.max())]
    out["episodes_pos_within_1m"] = int((dd <= 1.0).sum())
    out["max_cas_diff_kt"] = float(max(p["max_cas_diff_kt"] for p in per_ep))
    # CAS drift under each side: last-decision CAS vs first, per episode
    for tag, t in (("a", ta), ("b", tb)):
        drift = [t[t[:, 0] == e][-1, 5] - t[t[:, 0] == e][0, 5] for e in range(n)]
        out[f"cas_drift_kt_{tag}_mean_minmax"] = [float(np.mean(drift)), float(np.min(drift)), float(np.max(drift))]
    print(json.dumps({k: v for k, v in out.items() if k != "per_episode"}, indent=1))
    for p in per_ep:
        print(p)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--side", choices=sorted(SIDES), required=True)
    r.add_argument("--model", default=None)
    r.add_argument("--episodes", type=int, default=20)
    r.add_argument("--seed", type=int, default=42)
    r.add_argument("--no-spd", action="store_true")
    r.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--json", default=None)
    args = p.parse_args()
    if args.cmd == "run":
        run(args.side, args.model, args.episodes, args.seed, args.out, args.no_spd)
    else:
        out = compare(args.a, args.b)
        if args.json:
            with open(args.json, "w") as fh:
                json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
