#!/usr/bin/env python3
"""Metagraph replay for Subnet StressLab.

Fetches a live subnet's validator weight vectors and stakes from the public,
keyless Taoswap API (https://api.taoswap.org), then replays them two ways:

1. stake-weighted consensus (what the chain effectively does), and
2. equal-weight consensus (one validator, one vote),

so a subnet owner can see how much of the outcome is stake concentration
rather than validator agreement. Also reports validator-stake concentration
(top-1 share, HHI, Nakamoto coefficient) and how concentrated the resulting
miner emission is.

Snapshots are saved as trimmed JSON (uid, stake, vtrust, weight entries) so
a replay is reproducible offline and citable: source URL + fetch time are
stored in the snapshot. No wallet, no key, read-only GETs.
"""
import argparse, datetime, json, math, os, urllib.request

API = "https://api.taoswap.org"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "subnet-stresslab/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_snapshot(netuid):
    """Live snapshot: every voter's stake + weight vector on one subnet."""
    data = _get(f"{API}/metagraph/{netuid}/weights/")
    voters = []
    for v in data.get("voters", []):
        entries = [{"uid": e["uid"], "share": e["share"]}
                   for e in v.get("entries", []) if e.get("share", 0) > 0]
        voters.append({"uid": v["uid"], "stake": v.get("stake", 0.0),
                       "vtrust": v.get("vtrust", 0.0),
                       "is_validator": bool(v.get("is_validator")),
                       "entries": entries})
    return {"netuid": netuid, "subnet": data.get("subnet", {}),
            "source": f"{API}/metagraph/{netuid}/weights/",
            "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "voters": voters}


def _consensus(voters, weighted=True):
    """Emission share per miner uid from validator weight vectors."""
    total_stake = sum(v["stake"] for v in voters) or 1.0
    out = {}
    for v in voters:
        w = (v["stake"] / total_stake) if weighted else 1.0 / max(1, len(voters))
        for e in v["entries"]:
            out[e["uid"]] = out.get(e["uid"], 0.0) + w * e["share"]
    tot = sum(out.values()) or 1.0
    return {uid: share / tot for uid, share in out.items()}


def _gini(values):
    xs = sorted(values)
    n, tot = len(xs), sum(xs)
    if not n or not tot:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * tot) - (n + 1) / n


def replay(snapshot):
    voters = [v for v in snapshot.get("voters", []) if v.get("entries")]
    if not voters:
        raise ValueError("snapshot has no voters with weight entries; "
                         "nothing to replay")
    for v in voters:
        if not math.isfinite(v.get("stake", 0.0)) or v.get("stake", 0.0) < 0:
            raise ValueError(f"voter {v.get('uid')} has invalid stake "
                             f"{v.get('stake')!r}")
        for e in v["entries"]:
            if not math.isfinite(e.get("share", 0.0)) or e.get("share", 0.0) < 0:
                raise ValueError(f"voter {v.get('uid')} has invalid share "
                                 f"{e.get('share')!r}")
    stakes = sorted((v["stake"] for v in voters), reverse=True)
    total_stake = sum(stakes) or 1.0
    shares = [s / total_stake for s in stakes]
    nakamoto, acc = 0, 0.0
    for s in shares:
        acc += s
        nakamoto += 1
        if acc > 0.5:
            break
    stake_w = _consensus(voters, weighted=True)
    equal_w = _consensus(voters, weighted=False)
    uids = set(stake_w) | set(equal_w)
    # How far stake weighting moves the outcome vs one-validator-one-vote.
    tv_distance = 0.5 * sum(abs(stake_w.get(u, 0) - equal_w.get(u, 0)) for u in uids)
    top = sorted(stake_w.items(), key=lambda kv: -kv[1])[:10]
    return {
        "netuid": snapshot["netuid"],
        "subnet_name": snapshot.get("subnet", {}).get("name"),
        "fetched_at": snapshot.get("fetched_at"),
        "source": snapshot.get("source"),
        "voters": len(voters),
        "miners_scored": len(uids),
        "validator_stake": {
            "top1_share": round(shares[0], 4) if shares else 0.0,
            "top3_share": round(sum(shares[:3]), 4),
            "hhi": round(sum(s * s for s in shares), 4),
            "nakamoto": nakamoto,
        },
        "emission_stake_weighted": {
            "top10_share": round(sum(s for _, s in top), 4),
            "gini": round(_gini(list(stake_w.values())), 4),
            "top_miners": [{"uid": u, "share": round(s, 4)} for u, s in top],
        },
        "emission_equal_weight": {
            "gini": round(_gini(list(equal_w.values())), 4),
        },
        "stake_vs_equal_tv_distance": round(tv_distance, 4),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--netuid", type=int, default=1)
    ap.add_argument("--snapshot", metavar="PATH",
                    help="replay a saved snapshot instead of fetching live")
    ap.add_argument("--save", metavar="PATH", help="save the fetched snapshot here")
    a = ap.parse_args()
    if a.snapshot:
        with open(a.snapshot, encoding="utf-8") as f:
            snap = json.load(f)
    else:
        snap = fetch_snapshot(a.netuid)
        if a.save:
            os.makedirs(os.path.dirname(a.save) or ".", exist_ok=True)
            with open(a.save, "w", encoding="utf-8") as f:
                json.dump(snap, f, indent=1)
            print(f"snapshot saved to {a.save}")
    try:
        result = replay(snap)
    except (ValueError, KeyError) as exc:
        raise SystemExit(f"error: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
