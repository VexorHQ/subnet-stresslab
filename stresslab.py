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


def run_round(miners, rng, copy_lag=0.85, defenses=None, validator_noise=0.0,
              defense_fp=0.0):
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
            # False positives: defenses are not free. Similarity clustering
            # flags honest near-duplicates, identity costs hit honest
            # newcomers, audits occasionally zero an honest round. Without
            # this term "turn every defense to max" always wins, which is
            # a modelling artefact, not a design recommendation.
            if defense_fp:
                v *= 1.0 - 0.3 * defense_fp * defenses["similarity_penalty"]
                v /= 1.0 + 0.2 * defense_fp * defenses["identity_cost"]
                if rng.random() < defense_fp * defenses["collusion_audit"]:
                    v *= 0.5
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


def _check_unit(name, value):
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1, got {value!r}")


def _check_defenses(defenses):
    unknown = set(defenses or ()) - set(DEFAULT_DEFENSES)
    if unknown:
        raise ValueError(f"unknown defense(s) {sorted(unknown)}; "
                         f"choose from {sorted(DEFAULT_DEFENSES)}")
    for name, value in (defenses or {}).items():
        _check_unit(name, value)


def reward_rule(scores, rule, temp=0.08, top_k=10, cap_mult=2.0):
    if rule not in RULES:
        raise ValueError(f"unknown rule {rule!r}; choose from {list(RULES)}")
    if not scores:
        raise ValueError("scores must not be empty")
    if any(not math.isfinite(x) or x < 0 for x in scores):
        raise ValueError("scores must be finite and non-negative")
    if temp <= 0:
        raise ValueError(f"temp must be positive, got {temp!r}")
    if top_k < 1:
        raise ValueError(f"top_k must be at least 1, got {top_k!r}")
    if cap_mult <= 0:
        raise ValueError(f"cap_mult must be positive, got {cap_mult!r}")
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


def make_validators(count, rng, concentration=1.2, colluding_share=0.0):
    """Validators with lognormal stake (concentration = log-sd; 0 = equal).

    A colluding validator inflates colluding-ring miners and deflates honest
    ones in its own weight vector; how much that matters depends entirely on
    its stake share, which is the point of modelling stake at all.
    """
    validators = []
    for i in range(count):
        stake = math.exp(rng.gauss(0.0, concentration)) if concentration else 1.0
        validators.append({"stake": stake,
                           "colluding": rng.random() < colluding_share})
    return validators


def stake_weighted_rewards(miners, scores, rule, validators, rng,
                           kappa=0.5, validator_noise=0.05):
    """Yuma-style aggregation: per-validator weight vectors, consensus clip.

    Each validator observes noisy scores (colluding ones bias theirs), turns
    them into a weight vector via the reward rule, then every entry is
    clipped at the stake-weighted kappa-quantile across validators before
    the stake-weighted sum. kappa=0.5 is the chain's usual median clip.
    """
    n = len(scores)
    total_stake = sum(v["stake"] for v in validators) or 1.0
    vectors = []
    for v in validators:
        observed = []
        for m, s in zip(miners, scores):
            x = s + rng.gauss(0.0, validator_noise)
            if v["colluding"]:
                x = x * 1.6 if m["strategy"] == "colluding" else x * 0.7
            observed.append(max(0.0, min(1.0, x)))
        vectors.append(reward_rule(observed, rule))
    out = [0.0] * n
    for i in range(n):
        pairs = sorted((vectors[v][i], validators[v]["stake"])
                       for v in range(len(validators)))
        acc, clip = 0.0, pairs[-1][0]
        for value, stake in pairs:
            acc += stake / total_stake
            if acc >= kappa:
                clip = value
                break
        out[i] = sum(min(vectors[v][i], clip) * validators[v]["stake"]
                     for v in range(len(validators))) / total_stake
    tot = sum(out) or 1.0
    return [x / tot for x in out]


def simulate(n=64, rounds=200, rule="proportional", seed=7, mix=None,
             defenses=None, validator_noise=0.0, validators=0,
             stake_concentration=1.2, colluding_validator_share=0.0,
             kappa=0.5, defense_fp=0.0):
    if n < 1:
        raise ValueError(f"miners must be at least 1, got {n!r}")
    if rounds < 1:
        raise ValueError(f"rounds must be at least 1, got {rounds!r}")
    if rule not in RULES:
        raise ValueError(f"unknown rule {rule!r}; choose from {list(RULES)}")
    _check_defenses(defenses)
    _check_unit("defense_fp", defense_fp)
    _check_unit("colluding_validator_share", colluding_validator_share)
    if not math.isfinite(validator_noise) or validator_noise < 0:
        raise ValueError(f"validator_noise must be non-negative, got {validator_noise!r}")
    if validators < 0:
        raise ValueError(f"validators must be non-negative, got {validators!r}")
    if not math.isfinite(stake_concentration) or stake_concentration < 0:
        raise ValueError("stake_concentration must be non-negative, "
                         f"got {stake_concentration!r}")
    if not 0.0 < kappa <= 1.0:
        raise ValueError(f"kappa must be in (0, 1], got {kappa!r}")
    if mix is not None:
        unknown = set(mix) - set(STRATEGIES)
        if unknown:
            raise ValueError(f"unknown strategies {sorted(unknown)}; "
                             f"choose from {list(STRATEGIES)}")
        for name, share in mix.items():
            _check_unit(f"mix[{name!r}]", share)
        if sum(mix.values()) > 1.0 + 1e-9:
            raise ValueError(f"mix shares must sum to at most 1, got {sum(mix.values())}")
    rng = random.Random(seed)
    mix = mix or SCENARIOS["baseline"]
    miners = make_miners(n, mix, rng)
    vals = (make_validators(validators, rng, stake_concentration,
                            colluding_validator_share) if validators else [])
    earned = [0.0] * n
    for _ in range(rounds):
        scores = run_round(miners, rng, defenses=defenses, validator_noise=validator_noise,
                           defense_fp=defense_fp)
        if vals:
            rewards = stake_weighted_rewards(miners, scores, rule, vals, rng,
                                             kappa=kappa)
        else:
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
    seeds = list(seeds)
    if not seeds:
        raise ValueError("sweep needs at least one seed")
    if not rules or any(r not in RULES for r in rules):
        raise ValueError(f"unknown rule(s) in {list(rules)}; choose from {list(RULES)}")
    _check_defenses(defenses)
    scenarios = scenarios or SCENARIOS
    rows = []
    for scen_name, mix in scenarios.items():
        for rule in rules:
            runs = [simulate(n, rounds, rule, seed=s, mix=mix, defenses=defenses,
                             validator_noise=validator_noise) for s in seeds]
            gaming = [r["gaming_share"] for r in runs]
            ginis = [r["gini"] for r in runs]
            ordered = sorted(gaming)
            rows.append({
                "scenario": scen_name, "rule": rule, "seeds": len(gaming),
                "gaming_mean": round(statistics.mean(gaming), 4),
                "gaming_sd": round(statistics.pstdev(gaming), 4) if len(gaming) > 1 else 0.0,
                # Tail risk: the bad-luck outcome an owner must survive,
                # not just the average. p90 via nearest-rank.
                "gaming_p90": round(ordered[min(len(ordered) - 1,
                    math.ceil(0.9 * len(ordered)) - 1)], 4),
                "gaming_worst": round(max(gaming), 4),
                "gini_mean": round(statistics.mean(ginis), 4),
            })
    return rows


def sweep_markdown(rows):
    lines = ["| Scenario | Rule | Gaming leakage (mean ± sd) | p90 tail | Worst | Gini |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['rule']} | "
                     f"{r['gaming_mean']:.1%} ± {r['gaming_sd']:.1%} | "
                     f"{r.get('gaming_p90', r['gaming_mean']):.1%} | "
                     f"{r.get('gaming_worst', r['gaming_mean']):.1%} | {r['gini_mean']:.3f} |")
    return "\n".join(lines)


def sweep_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def defense_rows(n=64, rounds=200, seeds=range(20)):
    """Baseline leakage per defense (proportional rule), for the dashboard."""
    variants = [
        ("none", {}),
        ("similarity", {"similarity_penalty": 0.6}),
        ("identity cost", {"identity_cost": 0.5}),
        ("collusion audit", {"collusion_audit": 0.3}),
        ("all three", {"similarity_penalty": 0.6, "identity_cost": 0.5,
                       "collusion_audit": 0.3}),
    ]
    out = []
    for label, defenses in variants:
        runs = [simulate(n, rounds, "proportional", seed=s, defenses=defenses)
                for s in seeds]
        gaming = [r["gaming_share"] for r in runs]
        out.append({"label": label,
                    "gaming_mean": round(statistics.mean(gaming), 4),
                    "gaming_sd": round(statistics.pstdev(gaming), 4)})
    return out


def recommend(n=64, rounds=200, seeds=range(20)):
    """Design recommendation per scenario, scored on mean + tail, not mean alone.

    Score = mean leakage + 0.5 * p90 leakage + 0.1 * Gini. A rule that wins
    on average but hands the pot to a colluding ring in the tail (top-k)
    is penalised for exactly that.
    """
    rows = sweep(n, rounds, seeds=seeds)
    defended = sweep(n, rounds, seeds=seeds, rules=("proportional",),
                     defenses={"similarity_penalty": 0.6, "identity_cost": 0.5,
                               "collusion_audit": 0.3})
    for r in defended:
        r["rule"] = "proportional+defenses"
    recs = []
    for scen in SCENARIOS:
        cands = [r for r in rows + defended if r["scenario"] == scen]
        for r in cands:
            r["score"] = round(r["gaming_mean"] + 0.5 * r["gaming_p90"]
                               + 0.1 * r["gini_mean"], 4)
        best = min(cands, key=lambda r: r["score"])
        recs.append({"scenario": scen, "recommended": best["rule"],
                     "leakage_mean": best["gaming_mean"],
                     "leakage_p90": best["gaming_p90"], "gini": best["gini_mean"],
                     "score": best["score"]})
    return recs


def dashboard_html(rows, title=None, n=64, rounds=200, seeds=range(20)):
    # Defense panel must use the same sweep parameters as the table,
    # otherwise a custom --miners/--rounds dashboard mixes two experiments.
    from dashboard import dashboard_html as _html
    return _html(rows, defense_rows(n=n, rounds=rounds, seeds=seeds))


def parse_defenses(text):
    defenses = dict(DEFAULT_DEFENSES)
    if not text:
        return defenses
    for pair in text.split(","):
        key, sep, val = pair.partition("=")
        key = key.strip()
        if key not in defenses:
            raise SystemExit(f"unknown defense {key!r}; choose from {sorted(defenses)}")
        if not sep:
            raise SystemExit(f"defense {key!r} needs a value, e.g. {key}=0.5")
        try:
            value = float(val)
        except ValueError:
            raise SystemExit(f"defense {key!r} value {val!r} is not a number")
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise SystemExit(f"defense {key!r} must be between 0 and 1, got {value}")
        defenses[key] = value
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
    ap.add_argument("--defense-fp", type=float, default=0.0,
                    help="false-positive rate of defenses on honest miners (0..1)")
    ap.add_argument("--validators", type=int, default=0,
                    help="stake-weighted validators with consensus clip (0 = off)")
    ap.add_argument("--stake-concentration", type=float, default=1.2,
                    help="log-sd of validator stake; 0 = equal stake")
    ap.add_argument("--colluding-validators", type=float, default=0.0,
                    help="share of validators biasing weights to the ring")
    ap.add_argument("--sweep", action="store_true", help="multi-seed sweep over all scenarios")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--format", default="json", choices=("json", "md", "csv"))
    ap.add_argument("--recommend", action="store_true",
                    help="recommend a rule+defense design per scenario (mean+tail score)")
    ap.add_argument("--html", metavar="PATH", help="write static dashboard HTML (implies --sweep)")
    a = ap.parse_args()
    defenses = parse_defenses(a.defenses)
    rules = [r.strip() for r in a.rules.split(",") if r.strip()]
    if a.miners < 1 or a.rounds < 1 or a.seeds < 1:
        ap.error("--miners, --rounds and --seeds must all be at least 1")
    if not rules or any(r not in RULES for r in rules):
        ap.error(f"unknown rule(s) in {a.rules!r}; choose from {list(RULES)}")
    for name, value in (("--defense-fp", a.defense_fp),
                        ("--colluding-validators", a.colluding_validators)):
        if not 0.0 <= value <= 1.0:
            ap.error(f"{name} must be between 0 and 1, got {value}")
    if a.validator_noise < 0 or a.validators < 0 or a.stake_concentration < 0:
        ap.error("--validator-noise, --validators and --stake-concentration "
                 "must be non-negative")

    if a.recommend:
        for r in recommend(a.miners, a.rounds, seeds=range(a.seeds)):
            print(f"{r['scenario']:18s} -> {r['recommended']:26s} "
                  f"leakage {r['leakage_mean']:.1%} (p90 {r['leakage_p90']:.1%}, "
                  f"Gini {r['gini']:.3f})")
        return

    if a.sweep or a.html:
        rows = sweep(a.miners, a.rounds, seeds=range(a.seeds), rules=rules,
                     defenses=defenses, validator_noise=a.validator_noise)
        if a.html:
            with open(a.html, "w", encoding="utf-8") as f:
                f.write(dashboard_html(rows, n=a.miners, rounds=a.rounds,
                                       seeds=range(a.seeds)))
            print(f"dashboard written to {a.html}")
        if a.format == "md":
            print(sweep_markdown(rows))
        elif a.format == "csv":
            print(sweep_csv(rows), end="")
        elif not a.html:
            print(json.dumps(rows, indent=2))
        return

    results = [simulate(a.miners, a.rounds, r, a.seed, mix=SCENARIOS[a.scenario],
                        defenses=defenses, validator_noise=a.validator_noise,
                        validators=a.validators,
                        stake_concentration=a.stake_concentration,
                        colluding_validator_share=a.colluding_validators,
                        defense_fp=a.defense_fp) for r in rules]
    print(json.dumps(results, indent=2))
    best = min(results, key=lambda r: r["gaming_share"])
    print(f"\nLowest gaming leakage: {best['rule']} at {best['gaming_share']:.1%} of emission")


if __name__ == "__main__":
    main()
