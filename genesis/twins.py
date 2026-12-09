"""Experiment 004: change exposure while holding newborn wiring fixed."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
from collections import Counter
from pathlib import Path
from statistics import fmean

from .retention import ARMS, SIZE, network_hash, percentile, stage
from .simulation import RateNetwork


def classify(a, b):
    if a == 0 or b == 0:
        return "tie"
    if a > 0 and b < 0:
        return "aligned"
    if a < 0 and b > 0:
        return "opposed"
    return "both_A" if a > 0 else "both_B"


def wilson(count, n):
    z = 1.959963984540054
    p = count / n
    denom = 1 + z*z/n
    center = (p + z*z/(2*n)) / denom
    width = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / denom
    return max(0, center-width), min(1, center+width)


def run_seed(seed):
    probes, endpoints, effects = [], [], []
    birth = None
    for arm in ARMS:
        preferences = []
        fixed_traces = []
        for assigned in ("A", "B"):
            other = "B" if assigned == "A" else "A"
            net = RateNetwork(SIZE, seed)
            initial = network_hash(net)
            if birth is not None and initial != birth:
                raise RuntimeError("Initial networks differ")
            birth = initial
            topology = [tuple(edges) for edges in net.incoming]
            schedule = [other, assigned]*10 if arm == "balanced" else [assigned]*20
            stage(net, schedule, arm != "fixed")
            endpoint = network_hash(net)
            if topology != [tuple(edges) for edges in net.incoming] or (arm == "fixed" and endpoint != birth):
                raise RuntimeError("Topology or fixed weights changed")
            washout = stage(net, ["off"]*20, False)
            weights = [w for edges in net.incoming for w in edges.values()]
            key = dict(seed=seed, arm=arm, assigned=assigned)
            endpoints.append(dict(**key, birth=birth, endpoint=endpoint,
                                  weight_cap=weights.count(0.3)/len(weights), washout_mean=washout["final_mean"]))
            scores = {}
            for channel in ("A", "B"):
                net.activity = [0.0]*SIZE
                trace = []
                stage(net, [channel]*5, False, trace)
                scores[channel] = fmean(r["response"] for r in trace)
                probes.extend(dict(**key, channel=channel, **r) for r in trace)
                if arm == "fixed":
                    fixed_traces.append(trace)
            if network_hash(net) != endpoint:
                raise RuntimeError("Washout or probes changed weights")
            preferences.append(scores["A"] - scores["B"])
        if arm == "fixed" and fixed_traces[:2] != fixed_traces[2:]:
            raise RuntimeError("Fixed twins differ after reset")
        a, b = preferences
        effects.append(dict(seed=seed, arm=arm, preference_A_twin=a, preference_B_twin=b,
                            category=classify(a, b), effect=(a-b)/2))
    return probes, endpoints, effects


def summarize(rows):
    arms = {}
    effects = {}
    for arm in ARMS:
        group = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["seed"])
        effects[arm] = {r["seed"]: r["effect"] for r in group}
        counts = Counter(r["category"] for r in group)
        arms[arm] = dict(categories=dict(counts), mean_effect=fmean(effects[arm].values()),
                         reversal_fraction=counts["aligned"]/len(group),
                         wilson=wilson(counts["aligned"], len(group)))
    diffs = [v-effects["balanced"][s] for s, v in effects["adaptive"].items()]
    rng = random.Random(917)
    draws = sorted(fmean(diffs[rng.randrange(len(diffs))] for _ in diffs) for _ in range(10000))
    interval = [percentile(draws, p) for p in (0.025, 0.975)]
    return dict(arms=arms, adaptive_minus_balanced=fmean(diffs), interval=interval,
                supports_shift=interval[0] > 0, supports_majority=arms["adaptive"]["wilson"][0] > 0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new directory")
    probes, endpoints, effects = [], [], []
    for seed in range(224, 288):
        trace, networks, pairs = run_seed(seed)
        probes.extend(trace)
        endpoints.extend(networks)
        effects.extend(pairs)
    summary = summarize(effects)
    out.mkdir(parents=True)
    root = Path(__file__).resolve().parent.parent
    files = [Path(__file__), root/"genesis/retention.py", root/"genesis/simulation.py",
             root/"experiments/protocols/004.md"]
    for name, rows in (("probes", probes), ("endpoints", endpoints), ("pairs", effects)):
        path = out/(name+".csv")
        with path.open("x", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        files.append(path)
    manifest = dict(protocol="004", python=platform.python_version(), seeds=list(range(224,288)),
                    summary=summary, hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
