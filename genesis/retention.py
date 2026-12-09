"""Experiment 002: matched familiar and novel probes after activity reset."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
from pathlib import Path
from statistics import fmean

from .simulation import RateNetwork


SIZE = 128
READOUT = 16
ARMS = ("adaptive", "fixed", "balanced")
DRIVES = {
    "A": [0.8 if i < 8 else 0.0 for i in range(SIZE)],
    "B": [0.8 if 8 <= i < READOUT else 0.0 for i in range(SIZE)],
    "off": [0.0] * SIZE,
}


def exposure(seed, arm):
    trained = "AB"[seed % 2]
    if arm == "balanced":
        order = "AB" if seed % 4 in (0, 3) else "BA"
        return list(order * 10)
    return [trained] * 20


def network_hash(net):
    data = json.dumps(net.incoming, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def stage(net, schedule, plastic, probes=None):
    at_ceiling = 0
    peak = 0.0
    for tick, channel in enumerate(schedule, 1):
        net.step(DRIVES[channel], plasticity=plastic)
        if not all(0 <= x <= 1 for x in net.activity):
            raise ValueError("Activity outside the finite unit interval")
        if plastic and not all(0 <= w <= 0.3 for edges in net.incoming for w in edges.values()):
            raise ValueError("Weight outside the finite allowed interval")
        at_ceiling += net.activity.count(1.0)
        peak = max(peak, max(net.activity))
        if probes is not None:
            probes.append(dict(tick=tick, response=fmean(net.activity[READOUT:])))
    return dict(peak=peak, ceiling_fraction=at_ceiling / (len(schedule) * SIZE),
                final_mean=fmean(net.activity))


def run_seed(seed):
    trained = "AB"[seed % 2]
    probes, diagnostics = [], []
    differences = {}
    birth = None
    for arm in ARMS:
        net = RateNetwork(SIZE, seed)
        initial = network_hash(net)
        if birth is not None and initial != birth:
            raise RuntimeError("Unmatched initial network")
        birth = initial
        topology = [tuple(edges) for edges in net.incoming]
        key = dict(seed=seed, arm=arm, trained=trained)
        training = stage(net, exposure(seed, arm), arm != "fixed")
        endpoint = network_hash(net)
        if topology != [tuple(edges) for edges in net.incoming] or (arm == "fixed" and endpoint != birth):
            raise RuntimeError("Topology or fixed control changed")
        weights = [w for edges in net.incoming for w in edges.values()]
        weights_at_cap = weights.count(0.3) / len(weights)
        stages = [("exposure", training), ("washout", stage(net, ["off"] * 20, False))]
        scores = {}
        for channel in ("A", "B"):
            net.activity = [0.0] * SIZE
            trace = []
            stages.append(("probe_" + channel, stage(net, [channel] * 5, False, trace)))
            scores[channel] = fmean(row["response"] for row in trace)
            probes.extend(dict(**key, probe=channel, **r) for r in trace)
        if network_hash(net) != endpoint:
            raise RuntimeError("Probe or washout changed weights")
        diagnostics.extend(dict(**key, stage=name, birth=birth, endpoint=endpoint,
                                weight_ceiling_fraction=weights_at_cap, **values)
                           for name, values in stages)
        novel = "B" if trained == "A" else "A"
        differences[arm] = scores[trained] - scores[novel]
    effects = dict(seed=seed, trained=trained, **differences,
                   primary=differences["adaptive"] - differences["fixed"],
                   gain_check=differences["adaptive"] - differences["balanced"])
    return probes, diagnostics, effects


def percentile(ordered, probability):
    pos = (len(ordered) - 1) * probability
    floor = math.floor(pos)
    return ordered[floor] + (pos - floor) * (ordered[math.ceil(pos)] - ordered[floor])


def paired_summary(effects):
    rng = random.Random(917)
    fields = ("primary", "gain_check")
    draws = {key: [] for key in fields}
    for _ in range(10000):
        sample = [effects[rng.randrange(len(effects))] for _ in effects]
        for key in fields:
            draws[key].append(fmean(r[key] for r in sample))
    results = {}
    for key in fields:
        ordered = sorted(draws[key])
        values = [r[key] for r in effects]
        results[key] = dict(mean=fmean(values), low=percentile(ordered, 0.025),
                            high=percentile(ordered, 0.975), positive=sum(v > 0 for v in values))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new output directory")
    probes, diagnostics, effects = [], [], []
    for seed in range(30):
        trace, stats, result = run_seed(seed)
        probes.extend(trace)
        diagnostics.extend(stats)
        effects.append(result)
    summary = paired_summary(effects)
    out.mkdir(parents=True)
    files = []
    for name, rows in (("probes", probes), ("diagnostics", diagnostics), ("seed_effects", effects)):
        path = out / (name + ".csv")
        with path.open("x", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        files.append(path)
    root = Path(__file__).resolve().parent.parent
    files.extend([root / "genesis/simulation.py", Path(__file__), root / "experiments/protocols/002.md"])
    manifest = dict(protocol="002", seeds=list(range(30)), python=platform.python_version(),
                    bootstrap_seed=917, resamples=10000, summary=summary,
                    supports_H001=all(r["low"] > 0 for r in summary.values()),
                    hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
