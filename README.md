# Subnet StressLab

Local stress tester for Bittensor subnet incentive design. Before you burn TAO
registering a subnet, find out how much of your emission leaks to copycats,
sybils, and colluding rings under each reward rule — and which defenses
actually plug the leak.

Built during the 2026 Bittensor Global Hackathon (Track 2: Tools and
Infrastructure). New code, written for this hackathon. AI-assisted development,
disclosed here.

## Run

```bash
python3 stresslab.py                       # compare 5 reward rules, 64 miners, 200 rounds
python3 stresslab.py --scenario sybil_heavy --miners 128 --rounds 500 --seed 42
python3 stresslab.py --sweep --seeds 20 --format md     # multi-seed sweep, all scenarios
python3 stresslab.py --sweep --html docs/index.html     # static dashboard
python3 stresslab.py --defenses similarity_penalty=0.6,identity_cost=0.5,collusion_audit=0.3
python3 stresslab.py --validator-noise 0.05
```

No dependencies, no network, no wallet. Deterministic per seed.
Tests: `pytest tests -q` (8 tests).

## What it models

Five miner strategies — honest, lazy, copycat (replays the best honest answer
slightly degraded), sybil (many identities, same mediocre work), colluding
(ring inflates its own scores) — across five population scenarios
(baseline, honest majority, copycat/sybil/collusion heavy), scored over
repeated rounds under five reward rules: proportional, softmax, top-k,
clipped proportional (iterative water-filling cap), and sqrt-dampened.

Optional defenses model countermeasures a subnet owner can deploy:
answer-similarity penalties against copycats, identity costs against sybils,
and random audits against colluding rings. Validator scoring noise is
available as a knob.

Output: emission share per strategy, per-miner earnings, total gaming
leakage, and a Gini coefficient; sweeps report mean ± sd over seeds in
JSON, Markdown, or CSV, plus a self-contained HTML dashboard.

## Findings (20-seed sweep — see ANALYSIS.md)

- **Single-seed results mislead.** Softmax leaked 64.6% on seed 7 but
  averages 38.5% ± 15.2% over 20 seeds. Design against the sweep.
- **Top-k has the lowest mean leakage, worst tail.** Gini 0.82; when
  colluders take the top slots, nearly all emission goes to the ring.
- **Clipping does not reduce leakage** — it redistributes emission to other
  gaming strategies. Caps control concentration, not gaming.
- **Defenses beat rule choice.** Similarity penalty + identity cost +
  collusion audit cut baseline leakage 35.8% → 25.6% under plain
  proportional, with lower variance than any rule switch.
- **Composition dominates.** Gaming-heavy populations roughly triple leakage
  under every rule.

## Roadmap

- Stake-weighted validator consensus and registration-burn dynamics
- Copycat detection via answer-similarity clustering on real outputs
- Import a real subnet's metagraph snapshot and replay its weights
- Interactive dashboard with live parameter sliders

## License

MIT
