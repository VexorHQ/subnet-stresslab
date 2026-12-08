import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from stresslab import simulate, reward_rule, sweep, RULES, SCENARIOS

def test_rewards_sum_to_one():
    for rule in RULES:
        r = reward_rule([0.1, 0.5, 0.9, 0.3], rule)
        assert abs(sum(r) - 1.0) < 1e-9, rule

def test_clipped_actually_caps():
    # Regression: cap_mult=3 never bound, so clipped == proportional.
    scores = [1.0] + [0.1] * 63
    clipped = reward_rule(scores, "clipped")
    proportional = reward_rule(scores, "proportional")
    assert clipped != proportional
    assert max(clipped) <= 2.0 / 64 + 1e-9

def test_deterministic():
    assert simulate(seed=3) == simulate(seed=3)

def test_gaming_share_bounded():
    for rule in RULES:
        out = simulate(rule=rule)
        assert 0.0 <= out["gaming_share"] <= 1.0
        assert abs(sum(d["emission_share"] for d in out["by_strategy"].values()) - 1.0) < 0.01

def test_all_honest_no_gaming():
    out = simulate(mix={"honest": 1.0})
    assert out["gaming_share"] == 0.0

def test_defenses_reduce_leakage():
    base = simulate(rule="proportional", seed=11)
    defended = simulate(rule="proportional", seed=11, defenses={
        "similarity_penalty": 0.8, "identity_cost": 0.8, "collusion_audit": 0.8})
    assert defended["gaming_share"] < base["gaming_share"]

def test_sweep_shape_and_bounds():
    rows = sweep(seeds=range(3), rounds=50)
    assert len(rows) == len(SCENARIOS) * len(RULES)
    for r in rows:
        assert 0.0 <= r["gaming_mean"] <= 1.0
        assert r["gaming_sd"] >= 0.0

def test_validator_noise_runs():
    out = simulate(seed=5, validator_noise=0.05)
    assert 0.0 <= out["gaming_share"] <= 1.0

def test_sweep_tail_stats():
    rows = sweep(seeds=range(5), rounds=30)
    for r in rows:
        assert r["gaming_worst"] >= r["gaming_p90"] >= 0.0
        assert r["gaming_worst"] >= r["gaming_mean"] - 1e-9

def test_recommend_prefers_defenses_baseline():
    from stresslab import recommend
    recs = recommend(rounds=60, seeds=range(6))
    assert len(recs) == len(SCENARIOS)
    base = [r for r in recs if r["scenario"] == "baseline"][0]
    assert base["recommended"] == "proportional+defenses"

def test_defense_rows_monotonic_all_three():
    from stresslab import defense_rows
    rows = defense_rows(rounds=60, seeds=range(6))
    assert rows[-1]["gaming_mean"] < rows[0]["gaming_mean"]

def test_stake_weighted_runs_and_bounds():
    out = simulate(seed=5, validators=16, colluding_validator_share=0.25)
    assert 0.0 <= out["gaming_share"] <= 1.0
    assert abs(sum(d["emission_share"] for d in out["by_strategy"].values()) - 1.0) < 0.01

def test_equal_stake_validators_deterministic():
    a = simulate(seed=3, validators=8, stake_concentration=0.0)
    b = simulate(seed=3, validators=8, stake_concentration=0.0)
    assert a == b

def test_colluding_validators_raise_leakage():
    honest_vals = [simulate(seed=s, validators=16)["gaming_share"] for s in range(6)]
    colluding_vals = [simulate(seed=s, validators=16,
                               colluding_validator_share=0.5)["gaming_share"]
                      for s in range(6)]
    assert sum(colluding_vals) > sum(honest_vals)

def test_replay_snapshot_math():
    from replay import replay
    snap = {"netuid": 1, "subnet": {"name": "Test"}, "fetched_at": "t",
            "source": "fixture",
            "voters": [
                {"uid": 1, "stake": 90.0, "vtrust": 1.0, "is_validator": True,
                 "entries": [{"uid": 10, "share": 1.0}]},
                {"uid": 2, "stake": 10.0, "vtrust": 1.0, "is_validator": True,
                 "entries": [{"uid": 11, "share": 1.0}]},
            ]}
    out = replay(snap)
    assert out["validator_stake"]["top1_share"] == 0.9
    assert out["validator_stake"]["nakamoto"] == 1
    assert out["emission_stake_weighted"]["top_miners"][0] == {"uid": 10, "share": 0.9}
    assert out["stake_vs_equal_tv_distance"] == 0.4

def test_defense_fp_off_by_default_unchanged():
    d = {"similarity_penalty": 0.6, "identity_cost": 0.5, "collusion_audit": 0.3}
    assert simulate(seed=4, defenses=d) == simulate(seed=4, defenses=d, defense_fp=0.0)

def test_defense_false_positives_raise_leakage():
    d = {"similarity_penalty": 0.6, "identity_cost": 0.5, "collusion_audit": 0.3}
    clean = [simulate(seed=s, defenses=d)["gaming_share"] for s in range(6)]
    fp = [simulate(seed=s, defenses=d, defense_fp=0.6)["gaming_share"] for s in range(6)]
    assert sum(fp) > sum(clean)
