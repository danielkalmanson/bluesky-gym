# Multi-agent zero-shot evaluation: hold-course, arcs 400k, tanh 600k

2026-11-27. This is the first multi-agent number for any policy. Each single-agent checkpoint runs
unchanged as a shared policy on `CompetitionZooEnv`. Its MDP is ported per agent by
`experiments/envs/mdps/joint_cpa_ma.py`, and hold-course runs on the base zoo env.

**Protocol.** The first 1000 episodes of seed 42, with 10 agents and 5 obstacles: 10,000
agent-episodes per policy, the records `scripts/evaluate_competition.py --env ma` collects. Runs
used `experiments/eval_ma.py` in 3 shards per policy; `--check-shard` verifies that the shards
reproduce the sequential stream. All three policies saw identical scenarios. Differences below are
paired by episode: per-episode means over agents, n = 1000. Agents in one episode interact, so
agent-episodes are not independent. Raw CSVs: `artifacts/ma_zeroshot/`.

**Port check.** On all 10 agents of a seed-42 scenario, the port's observation equals
`JointCpaMissEnv`'s for the same geometry, with the other agents as intruders. All 22 keys match
to 0.0 once the spawn headings are matched. The single-agent env aims a spawned intruder with
`fn.get_hdg`, which differs from the generator's heading by up to 0.75°. The reward path pays the
50 reach bonus per agent and stays finite.

## Results (means per agent-episode)

| | hold | arcs 400k | tanh 600k |
|---|---:|---:|---:|
| goal % | 100.0 | 97.1 | 96.6 |
| clean goal % | 46.2 | **87.1** | 67.4 |
| flight time s | **848** | 1125 | 1159 |
| intrusion events | 0.877 | 1.262 | **0.825** |
| intrusion time s | **64.7** | 109.8 | 65.4 |
| agents with any LoS % | 58.0 | 68.0 | **54.0** |
| RA events | 0.799 | **0.129** | 0.399 |
| RA time s | 121.7 | **9.6** | 42.7 |
| sector exits | 0 | 0.068 | 0.070 |
| time outside sector s | 0 | 7.7 | 11.9 |

Paired differences (95% CI):

- **tanh − arcs:**
  - intrusions **−0.437** [−0.478, −0.396]
  - LoS time −44 s
  - clean −19.7 pp
  - RA time +33 s
  - flight +34 s
  - goal −0.5 pp
- **tanh − hold:**
  - intrusions **−0.052** [−0.083, −0.020], p = 0.001
  - intrusion time +0.7 s (tie)
  - any-LoS −4.0 pp
  - clean +21 pp
  - goal −3.5 pp
  - flight +311 s
- **arcs − hold:**
  - intrusions **+0.385** [+0.347, +0.424]
  - clean +41 pp
  - goal −2.9 pp

## What it means

1. **Gate 1 passes clearly.** On multi-agent intrusions the joint policy beats arcs by a third, a
   larger gap than in single-agent: there, tanh was 1.173 against arcs' 1.593, −0.42 off a higher
   base.
2. **tanh 600k is the first pure-network policy to beat hold-course on intrusion events**, though by
   only 6% (−0.05). In single-agent it only tied (+0.05, p = 0.30). Intrusion *time* still ties.
   Every agent running the same avoidance logic helps: both aircraft in a conflict react, even if
   each turn's direction is near chance.
3. **Arcs is worse than hold on traffic in multi-agent (+0.385).** Its obstacle detours put agents
   into each other's paths, and it cannot see them. Its 87% clean rate stays the best of the three.
4. Neither checkpoint dominates on the full metric set:
   - arcs wins obstacles and clean goal.
   - tanh wins traffic.
   - Hold wins flight time and goal rate, and pays for it with 122 s of RA time.
5. **Goal rate is about 97% for both networks against 100% for hold.** The ~3% failures appear in
   single-agent too (arcs 97.2%), so they are not a multi-agent effect.
6. The one HDG-formatting traceback (`core/actions.py:79`, a heading formatted in scientific
   notation) recurred once, in the tanh shard 0 log. One dropped command; no effect on the numbers.

## Next

- **Shared-policy multi-agent fine-tune from tanh 600k (plan C).** The gate is met. The question
  is whether training against reactive copies of itself turns the 6% edge into a real one, and
  wins back RA time.
- **Evaluate the 30 s runs (`sac_joint_cpa_band25_tanh_af{20,30}`) here as well as on single-agent.**
  `eval_ma.py --config <af config>` runs them at their own cadence.
