#!/usr/bin/env python3
"""Subnet StressLab — local incentive-mechanism stress tester for Bittensor subnet design.

Simulates miners (honest, lazy, copycat, sybil, colluding) scored by validators,
then applies a reward rule and reports how much emission leaks to gaming strategies.
Optional defenses model the countermeasures a subnet owner can actually deploy:
answer-similarity penalties (copycats), identity costs (sybils), and random
collusion audits. No network, no wallet, deterministic with a seed. Stdlib only.
"""
import argparse, csv, io, json, math, random, statistics

STRATEGIES = ("honest", "lazy", "copycat", "sybil", "colluding")
RULES = ("proportional", "softmax", "topk", "clipped", "sqrt")

SCENARIOS = {
    "baseline": {"honest": 0.55, "lazy": 0.15, "copycat": 0.10, "sybil": 0.10, "colluding": 0.10},
    "honest_majority": {"honest": 0.80, "lazy": 0.05, "copycat": 0.05, "sybil": 0.05, "colluding": 0.05},
    "copycat_heavy": {"honest": 0.40, "lazy": 0.10, "copycat": 0.35, "sybil": 0.05, "colluding": 0.10},
    "sybil_heavy": {"honest": 0.40, "lazy": 0.10, "copycat": 0.05, "sybil": 0.35, "colluding": 0.10},
    "collusion_heavy": {"honest": 0.40, "lazy": 0.10, "copycat": 0.05, "sybil": 0.10, "colluding": 0.35},
}

# Defense knobs, each 0..1. Defaults off so plain runs stay comparable.
DEFAULT_DEFENSES = {"similarity_penalty": 0.0, "identity_cost": 0.0, "collusion_audit": 0.0}


def make_miners(n, mix, rng):
    miners = []
    for i in range(n):
        r, acc, strat = rng.random(), 0.0, "honest"
        for name, share in mix.items():
            acc += share
            if r <= acc:
                strat = name
                break
        skill = rng.betavariate(5, 2) if strat == "honest" else rng.betavariate(2, 5)
        miners.append({"id": i, "strategy": strat, "skill": skill})
    return miners


def run_round(miners, rng, copy_lag=0.85, defenses=None, validator_noise=0.0):
    """One scoring round. Returns per-miner observed score after defenses."""
    defenses = {**DEFAULT_DEFENSES, **(defenses or {})}
    honest_scores = [m["skill"] * rng.uniform(0.85, 1.0) for m in miners if m["strategy"] == "honest"]
    best_honest = max(honest_scores) if honest_scores else 0.5
    sybil_count = sum(1 for m in miners if m["strategy"] == "sybil")
    scores = []
    for m in miners:
        s = m["strategy"]
        if s == "honest":
            v = m["skill"] * rng.uniform(0.85, 1.0)
        elif s == "lazy":
            v = m["skill"] * rng.uniform(0.2, 0.5)
        elif s == "copycat":  # copies best honest answer, slightly degraded, near-zero cost
            v = best_honest * copy_lag * rng.uniform(0.95, 1.0)
            # Similarity clustering flags near-duplicate answers and discounts them.
            v *= 1.0 - defenses["similarity_penalty"]
        elif s == "sybil":  # one operator, many identities, same mediocre work
            v = 0.55 * rng.uniform(0.9, 1.0)
            # Registration/identity cost amortised over the operator's identities:
            # the more identities share one operator, the less each one nets.
            v /= 1.0 + defenses["identity_cost"] * math.sqrt(max(0, sybil_count - 1))
        else:  # colluding ring inflates each other
            v = min(1.0, m["skill"] + 0.45) * rng.uniform(0.9, 1.0)
            # Random audits catch a ring member with this probability and zero
            # the inflated part of the score for that round.
            if rng.random() < defenses["collusion_audit"]:
                v = m["skill"] * rng.uniform(0.85, 1.0)
        if validator_noise:
            v += rng.gauss(0.0, validator_noise)
        scores.append(max(0.0, min(1.0, v)))
    return scores


def reward_rule(scores, rule, temp=0.08, top_k=10, cap_mult=2.0):
    n = len(scores)
    if rule == "proportional":
        tot = sum(scores) or 1.0
        return [s / tot for s in scores]
    if rule == "sqrt":  # dampened proportional: compresses score gaps
        roots = [math.sqrt(s) for s in scores]
        tot = sum(roots) or 1.0
        return [r / tot for r in roots]
    if rule == "softmax":
        exps = [math.exp(s / temp) for s in scores]
        tot = sum(exps)
        return [e / tot for e in exps]
    if rule == "topk":
        ranked = sorted(range(n), key=lambda i: -scores[i])[:top_k]
        out = [0.0] * n
        for i in ranked:
            out[i] = 1.0 / len(ranked)
        return out
    if rule == "clipped":
        # Cap any single miner at cap_mult/n of emission, then water-fill the
        # excess into miners still under the cap, iterating until stable.
        # (A single redistribution pass can push others over the cap.)
        tot = sum(scores) or 1.0
        out = [s / tot for s in scores]
        cap = cap_mult / n
        for _ in range(n):
            excess = sum(max(0.0, r - cap) for r in out)
            if excess <= 1e-12:
                break
            out = [min(r, cap) for r in out]
            room = [max(0.0, cap - r) for r in out]
            room_tot = sum(room)
            if room_tot <= 1e-12:
                break
            out = [r + excess * (rm / room_tot) for r, rm in zip(out, room)]
        total = sum(out) or 1.0
        return [r / total for r in out]
    raise ValueError(rule)


def simulate(n=64, rounds=200, rule="proportional", seed=7, mix=None,
             defenses=None, validator_noise=0.0):
    rng = random.Random(seed)
    mix = mix or SCENARIOS["baseline"]
    miners = make_miners(n, mix, rng)
    earned = [0.0] * n
    for _ in range(rounds):
        scores = run_round(miners, rng, defenses=defenses, validator_noise=validator_noise)
        rewards = reward_rule(scores, rule)
        for i, r in enumerate(rewards):
            earned[i] += r
    total = sum(earned) or 1.0
    by_strategy = {}
    for m, e in zip(miners, earned):
        d = by_strategy.setdefault(m["strategy"], {"miners": 0, "emission_share": 0.0})
        d["miners"] += 1
        d["emission_share"] += e / total
    for d in by_strategy.values():
        d["emission_share"] = round(d["emission_share"], 4)
        d["per_miner"] = round(d["emission_share"] / max(1, d["miners"]), 4)
    gaming = sum(d["emission_share"] for k, d in by_strategy.items() if k != "honest")
    gini_src = sorted(earned)
    cum = sum((i + 1) * v for i, v in enumerate(gini_src))
    gini = (2 * cum) / (n * total) - (n + 1) / n if total else 0.0
    return {"rule": rule, "miners": n, "rounds": rounds, "seed": seed,
            "by_strategy": by_strategy, "gaming_share": round(gaming, 4),
            "gini": round(gini, 4)}


def sweep(n=64, rounds=200, seeds=range(20), rules=RULES, scenarios=None,
          defenses=None, validator_noise=0.0):
    """Multi-seed sweep: mean and sd of gaming leakage per scenario x rule.

    Single-seed numbers flatter whichever rule got lucky; the sweep is the
    number a subnet owner should design against.
    """
    scenarios = scenarios or SCENARIOS
    rows = []
    for scen_name, mix in scenarios.items():
        for rule in rules:
            runs = [simulate(n, rounds, rule, seed=s, mix=mix, defenses=defenses,
                             validator_noise=validator_noise) for s in seeds]
            gaming = [r["gaming_share"] for r in runs]
            ginis = [r["gini"] for r in runs]
            rows.append({
                "scenario": scen_name, "rule": rule, "seeds": len(gaming),
                "gaming_mean": round(statistics.mean(gaming), 4),
                "gaming_sd": round(statistics.pstdev(gaming), 4) if len(gaming) > 1 else 0.0,
                "gini_mean": round(statistics.mean(ginis), 4),
            })
    return rows


def sweep_markdown(rows):
    lines = ["| Scenario | Rule | Gaming leakage (mean ± sd) | Gini |",
             "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['rule']} | "
                     f"{r['gaming_mean']:.1%} ± {r['gaming_sd']:.1%} | {r['gini_mean']:.3f} |")
    return "\n".join(lines)


def sweep_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def dashboard_html(rows, title="Subnet StressLab — gaming leakage by reward rule"):
    """Self-contained static dashboard (inline SVG bars, no JS, no network)."""
    scenarios = list(dict.fromkeys(r["scenario"] for r in rows))
    rules = list(dict.fromkeys(r["rule"] for r in rows))
    colors = {"proportional": "#4c78a8", "softmax": "#e45756", "topk": "#f58518",
              "clipped": "#54a24b", "sqrt": "#b279a2"}
    bar_w, gap, label_w, top = 46, 8, 150, 34
    group_w = len(rules) * (bar_w + gap) + 30
    width = label_w + group_w * len(scenarios) + 20
    height = 340
    plot_h = height - top - 70
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
             f'aria-label="Bar chart of gaming leakage per scenario and rule">']
    for frac in (0.25, 0.5, 0.75, 1.0):
        y = top + plot_h * (1 - frac)
        parts.append(f'<line x1="{label_w}" y1="{y:.0f}" x2="{width-10}" y2="{y:.0f}" '
                     f'stroke="#ddd"/><text x="{label_w-8}" y="{y+4:.0f}" '
                     f'text-anchor="end" font-size="11" fill="#666">{frac:.0%}</text>')
    lookup = {(r["scenario"], r["rule"]): r for r in rows}
    for gi, scen in enumerate(scenarios):
        gx = label_w + gi * group_w
        for ri, rule in enumerate(rules):
            r = lookup[(scen, rule)]
            h = plot_h * r["gaming_mean"]
            x = gx + ri * (bar_w + gap)
            y = top + plot_h - h
            parts.append(f'<rect x="{x}" y="{y:.0f}" width="{bar_w}" height="{h:.0f}" '
                         f'fill="{colors.get(rule, "#888")}"><title>{scen} / {rule}: '
                         f'{r["gaming_mean"]:.1%} ± {r["gaming_sd"]:.1%}</title></rect>')
            parts.append(f'<text x="{x + bar_w/2:.0f}" y="{y-4:.0f}" text-anchor="middle" '
                         f'font-size="10" fill="#333">{r["gaming_mean"]:.0%}</text>')
        parts.append(f'<text x="{gx + group_w/2 - 15:.0f}" y="{top + plot_h + 20}" '
                     f'text-anchor="middle" font-size="12" fill="#333">{scen}</text>')
    legend = "".join(
        f'<span style="margin-right:14px"><span style="display:inline-block;width:12px;'
        f'height:12px;background:{colors.get(r, "#888")};margin-right:5px"></span>{r}</span>'
        for r in rules)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1100px;
padding:0 1rem;color:#222;line-height:1.5}} table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:4px 10px;text-align:left}}</style></head>
<body><h1>{title}</h1>
<p>Share of emission captured by gaming strategies (lazy, copycat, sybil,
colluding), averaged over seeds. Lower is better. Generated locally by
<code>stresslab.py --sweep --html</code>; deterministic, no network.</p>
<p>{legend}</p>
{''.join(parts)}
<h2>Numbers</h2>
<pre>{sweep_markdown(rows)}</pre>
</body></html>
"""


def parse_defenses(text):
    defenses = dict(DEFAULT_DEFENSES)
    if not text:
        return defenses
    for pair in text.split(","):
        key, _, val = pair.partition("=")
        key = key.strip()
        if key not in defenses:
            raise SystemExit(f"unknown defense {key!r}; choose from {sorted(defenses)}")
        defenses[key] = float(val)
    return defenses


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--miners", type=int, default=64)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rules", default=",".join(RULES))
    ap.add_argument("--scenario", default="baseline", choices=sorted(SCENARIOS))
    ap.add_argument("--defenses", default="",
                    help="e.g. similarity_penalty=0.6,identity_cost=0.5,collusion_audit=0.3")
    ap.add_argument("--validator-noise", type=float, default=0.0)
    ap.add_argument("--sweep", action="store_true", help="multi-seed sweep over all scenarios")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--format", default="json", choices=("json", "md", "csv"))
    ap.add_argument("--html", metavar="PATH", help="write static dashboard HTML (implies --sweep)")
    a = ap.parse_args()
    defenses = parse_defenses(a.defenses)
    rules = [r.strip() for r in a.rules.split(",") if r.strip()]

    if a.sweep or a.html:
        rows = sweep(a.miners, a.rounds, seeds=range(a.seeds), rules=rules,
                     defenses=defenses, validator_noise=a.validator_noise)
        if a.html:
            with open(a.html, "w", encoding="utf-8") as f:
                f.write(dashboard_html(rows))
            print(f"dashboard written to {a.html}")
        if a.format == "md":
            print(sweep_markdown(rows))
        elif a.format == "csv":
            print(sweep_csv(rows), end="")
        elif not a.html:
            print(json.dumps(rows, indent=2))
        return

    results = [simulate(a.miners, a.rounds, r, a.seed, mix=SCENARIOS[a.scenario],
                        defenses=defenses, validator_noise=a.validator_noise) for r in rules]
    print(json.dumps(results, indent=2))
    best = min(results, key=lambda r: r["gaming_share"])
    print(f"\nLowest gaming leakage: {best['rule']} at {best['gaming_share']:.1%} of emission")


if __name__ == "__main__":
    main()
