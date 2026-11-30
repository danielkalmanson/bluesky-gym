# Gate 2: seed-42 evaluation of the 30 s / 20 s runs and the multi-agent fine-tune

2026-11-28. Official protocol: first 1000 episodes of seed 42, deterministic. Code at commit
`879fe42`. Raw data, the launcher (`launch.sh first|cont`) and the scripts are in
`experiments/reports/data/gate2_seed42/` (gitignored).

- Single-agent: per-episode CSVs and per-decision npz from `scripts/record.py`.
- Multi-agent: `experiments/eval_ma.py`, one row per agent-episode (10,000 per policy).
- Baselines: hold and tanh 600k (single-agent, copied from the tanh_rev analysis). Multi-agent
  baselines come from `artifacts/ma_zeroshot/`.
- Paired by episode; for multi-agent, the per-episode mean over agents (n = 1000).

Candidates:

- **af30 / af20:** `sac_joint_cpa_band25_tanh_af{30,20}`, from scratch at a 30 s / 20 s decision
  interval with per-second rescaled turn, speed and gamma.
- **maft:** `sac_ma_tanh_ft` (600k) and `sac_ma_tanh_ft_cont` (to 1.3M / 1.6M cumulative), a
  shared-policy multi-agent fine-tune of tanh 600k.

## Multi-agent (the main scoring goal)

| | hold | tanh 600k | af30 500k | af30 400k | **af20 500k** | maft 600k | maft 1.3M | maft 1.6M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| goal % | **100.0** | 96.6 | 96.1 | 92.7 | 96.8 | 98.6 | 98.8 | 98.4 |
| clean % | 46.2 | 67.4 | 77.9 | 76.6 | 77.3 | 80.0 | 79.2 | **81.7** |
| flight s | **848** | 1159 | 1152 | 1225 | 1155 | 1025 | 1024 | 1029 |
| intrusions | 0.877 | 0.825 | 0.792 | 0.955 | **0.729** | 0.866 | 0.828 | 0.856 |
| intrusion time s | 64.7 | 65.4 | 70.1 | 86.1 | **59.7** | 62.5 | 59.9 | 61.0 |
| RA time s | 121.7 | 42.7 | 18.2 | 22.6 | 22.9 | 22.7 | 23.8 | **16.7** |
| outside sector s | **0** | 11.9 | 6.4 | 2.7 | 6.4 | 3.7 | 7.1 | 8.8 |

Paired comparisons (95% CI):

- **vs hold, intrusions:**
  - af20 500k −0.147 [−0.179, −0.115]
  - af30 500k −0.085
  - tanh −0.052
  - maft 1.3M −0.049
  - maft 1.6M −0.020 (n.s.)
  - maft 600k −0.010 (n.s.)
- **maft 1.6M − af20 500k:**
  - intrusions +0.127 [+0.094, +0.160]
  - intrusion time +1.3 s (tie)
  - goal +1.6 pp
  - clean +4.5 pp
  - flight −126 s
  - RA time −6 s
- **af30 500k − af20 500k:**
  - intrusions +0.062 [+0.025, +0.100]
  - intrusion time +10 s
  - RA time −5 s

## Single-agent

| | hold | tanh 600k | af30 500k | af30 400k | af20 500k |
|---|---:|---:|---:|---:|---:|
| goal % | **100.0** | 98.2 | 96.6 | 93.9 | 97.0 |
| clean % | 43.7 | 67.3 | 76.3 | **76.5** | 72.2 |
| flight s | **852** | 1171 | 1257 | 1291 | 1210 |
| intrusions | 1.127 | 1.173 | 1.013 | 1.092 | **1.010** |
| intrusion time s | 96.3 | 95.8 | **78.6** | 90.9 | 78.7 |
| RA time s | 129.9 | 45.0 | 20.1 | **14.4** | 25.5 |

- **vs hold, intrusions:**
  - af30 500k −0.114 [−0.196, −0.032]
  - af20 500k −0.117 [−0.197, −0.037]
  - Intrusion time −18 s for both.
  - These are the first networks to beat hold on single-agent traffic (tanh +0.05, n.s.).
- **vs tanh 600k, intrusions:**
  - af30 500k −0.160
  - af20 500k −0.163
  - Both also gain clean and RA time, at a cost of +40 to +86 s flight and −1 to −2 pp goal.
- **af30 500k − af20 500k:**
  - intrusions +0.003 (tie)
  - clean +4.1 pp
  - RA time −5 s
  - flight +47 s

## Mechanism: persistence, not direction

| | decisions/episode | reversal rate | mean net heading change per 30 s | turn agreement |
|---|---:|---:|---:|---:|
| tanh 600k | 118 | 68.3% | 13.6° | 51.5% [50.4, 52.6] |
| af30 500k | 42 | 70.7% | 25.9° | 50.5% [48.8, 52.2] |
| af30 400k | 44 | 69.0% | 26.9° | 51.7% [50.1, 53.3] |
| af20 500k | 61 | 71.5% | 19.2° | 50.1% [48.7, 51.6] |

Turn agreement with the CPA-opening direction is still chance; no run reaches the 52% bar. The
policies still reverse on about 70% of decisions. But each turn is now held for 20–30 s, so the
net heading change per 30 s doubles. The gain is consistent with larger committed deviations,
not with picking the right side. Gate (a) fails; gate (b), intrusions vs hold, passes.

## Notes

- **Restart check.** The continuation run's step-0 eval reproduced `sac_ma_tanh_ft` 600k exactly
  (seed 43: 81.2% clean, 0.886 intrusions).
- **HDG formatting traceback.** The known one (`bluesky.stack.argparser.ArgumentError`, a heading
  in scientific notation) occurred once in each of 4 of the 6 multi-agent logs. One dropped
  command each.
- **Official harness still to run.** Final numbers must come from `scripts/evaluate_competition.py`
  with its two edit points wired to the chosen env and model. The evaluators here follow the
  same protocol but are not that script.

## Addendum, 29 Nov: multi-agent fine-tune from af20 500k (`sac_ma_af20_ft`)

The same seed-42 protocol (`launch.sh af20ft`). Multi-agent results:

| | hold | af20 500k | af20ft 200k | af20ft 300k | **af20ft 400k** | maft 1.6M |
|---|---:|---:|---:|---:|---:|---:|
| goal % | **100.0** | 96.8 | 97.5 | 97.5 | 97.9 | 98.4 |
| clean % | 46.2 | 77.3 | 81.4 | 85.1 | **86.0** | 81.7 |
| flight s | **848** | 1155 | 1078 | 1058 | 1064 | 1029 |
| intrusions | 0.877 | 0.729 | 0.685 | 0.687 | **0.659** | 0.856 |
| intrusion time s | 64.7 | 59.7 | 52.8 | **50.8** | 52.1 | 61.0 |
| agents with any LoS % | 58.0 | 50.2 | 48.4 | 48.4 | **47.1** | 56.3 |
| RA time s | 121.7 | 22.9 | 15.4 | 11.2 | **8.4** | 16.7 |
| outside sector s | **0** | 6.4 | 8.1 | 4.9 | 5.1 | 8.8 |

af20ft 400k paired comparisons:

- **vs hold:**
  - intrusions **−0.218** [−0.249, −0.186] (−25%)
  - intrusion time −12.6 s
  - RA time −113 s
  - clean +40 pp
  - goal −2.1 pp
  - flight +216 s
- **vs af20 500k:** better on every metric.
  - intrusions −0.070
  - intrusion time −7.6 s
  - clean +8.7 pp
  - RA time −14.5 s
  - goal +1.1 pp
  - flight −92 s
  - time outside sector −1.2 s
- **vs maft 1.6M:**
  - intrusions −0.197
  - intrusion time −8.9 s
  - clean +4.3 pp
  - RA time −8.3 s
  - time outside sector −3.6 s
  - in exchange for goal −0.5 pp and flight +34 s

**Single-agent regression.** af20ft 400k scores 1.254 intrusions (hold 1.127, af20 500k 1.010),
94.8% goal and 1315 s flight. It is a multi-agent-only model: the single-agent pick stays af20 /
af30 500k.

### Continuation to 1M (`sac_ma_af20_ft_cont`, `launch.sh af20cont`)

| | af20ft 400k | af20ft 900k | af20ft 1M |
|---|---:|---:|---:|
| goal % | 97.9 | 98.1 | **98.5** |
| clean % | **86.0** | 84.3 | 85.4 |
| flight s | 1064 | 1034 | **1026** |
| intrusions | **0.659** | 0.703 | 0.696 |
| intrusion time s | 52.1 | 51.3 | **50.0** |
| RA time s | **8.4** | 12.4 | 11.8 |
| outside sector s | 5.1 | 6.6 | **3.8** |

1M − 400k, paired:

- intrusions +0.037 [+0.010, +0.063]
- intrusion time −2.2 s (n.s.)
- RA time +3.4 s
- goal +0.6 pp
- flight −38 s
- time outside sector −1.3 s

**Plateau.** The extra 600k trade a little traffic and obstacle performance for efficiency. Seed
43 showed the same picture: 900k and 1M were level with 400k. **400k remains the multi-agent
pick**, since it has the best events and RA time. 1M is the alternative if goal rate and flight
time are weighted more.

Caveat: 400k was chosen among several checkpoints compared on seed 42 itself. Its 0.04 edge over
1M is within the range such a choice can inflate. Seed 43 did not separate them either.
