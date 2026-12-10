# Pitch draft — Subnet StressLab (DRAFT, belum final submit)

Track 2: Tools & Infrastructure — 2026 Bittensor Global Hackathon
Deadline: 12 Jan 2027 22:59 WIB. Builder: Vexor (solo).

## One-liner

Stress-test your subnet's incentive mechanism against copycats, sybils, and
colluding rings before you burn TAO registering it.

## Problem

Subnet owners pick reward rules by intuition. The failure mode only shows up
live, after registration burn and weeks of emission leaking to miners who
game the score instead of doing the work.

## What we built

A deterministic, dependency-free simulator: five miner strategies, five
population scenarios, five reward rules, three deployable defenses
(similarity penalty, identity cost, collusion audit), validator noise, and a
multi-seed sweep that reports gaming leakage as mean ± sd — stake-weighted validators with consensus clip, a live metagraph replay
(real validator weight vectors via public API), and an interactive
dashboard. Runs anywhere Python runs; no wallet; network only for replay.

## Headline results (20 seeds, 64 miners, 200 rounds)

- Top-k: lowest mean leakage, worst tail (Gini 0.82; collusion-heavy 53.8%).
- Clipping caps do not reduce leakage; they redistribute it to other gamers.
- Defenses beat rule choice: 35.8% → 25.6% baseline leakage with all three
  defenses under plain proportional.
- Single-seed demos mislead: softmax 64.6% on one seed, 38.5% ± 15.2% swept.
- Honest stake concentration barely moves leakage (35.8% → 35.6%); colluding
  validators do (38.7% at 50%). Real replay: SN8 top validator 47.1% of
  voter stake, Nakamoto 2; SN1 top validator 76.4%, Nakamoto 1.

## Demo script (2–3 min)

1. `python3 stresslab.py` — five rules, one seed, gaming leakage per strategy.
2. `python3 stresslab.py --sweep --seeds 20 --format md` — the honest numbers.
3. Re-run with `--defenses similarity_penalty=0.6,identity_cost=0.5,collusion_audit=0.3`.
4. Open the dashboard; point at top-k's collusion bar.

## Honest limits

Stylised strategies and synthetic scores in simulation; replay is a single
live snapshot per subnet, not epoch history. Relative design comparisons,
not emission forecasts. AI-assisted development and AI narration in the
demo video, disclosed; human narration script in NARRATION.md.

## Rubric map

- Incentive mechanism (30%): five strategies x five rules x three defenses,
  tail-risk (p90/worst) reporting, mean+tail recommendation engine.
- Technical execution (25%): working simulator + interactive dashboard,
  23 tests, deterministic, stdlib only, live demo,
  invalid inputs rejected with clear errors.
- Market relevance (15%): pre-registration check every subnet owner needs;
  no equivalent open tool.
- Bittensor suitability (10%): models emission leakage, the core
  miner/validator failure mode.
- Scalability (10%): 1024-miner sim in 0.51s; full sweep ~20s.
- Go-to-market (10%): free CLI/dashboard, hosted replay monitoring later.

## Next

Epoch-history replay; similarity clustering on real miner outputs;
registration-burn dynamics.
