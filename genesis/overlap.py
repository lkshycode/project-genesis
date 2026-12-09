"""Measure stimulus-specific transfer under partial input replacement."""
import argparse
import csv
import hashlib
import json
import platform
import random
from pathlib import Path
from statistics import fmean

from .retention import ARMS, SIZE, network_hash, percentile, stage
from .simulation import RateNetwork


def masks(seed):
    rng = random.Random(50000 + seed)
    groups = [list(range(i, i+8)) for i in (0, 8, 16)]
    for g in groups:
        rng.shuffle(g)
    grid = {}
    for k in range(9):
        for offset in range(8):
            a, b, c = [g[offset:] + g[:offset] for g in groups]
            grid[k, offset] = [tuple(sorted(g[:k] + c[k:])) for g in (a, b)]
    return grid


def probe(net, mask):
    net.activity = [0.0] * SIZE
    drive = [0.0] * SIZE
    for i in mask:
        drive[i] = 0.8
    readouts = []
    for _ in range(5):
        net.step(drive, plasticity=False)
        readouts.append(fmean(net.activity[24:]))
    return fmean(readouts)


def run_seed(seed):
    grid = masks(seed)
    distinct = sorted({m for pair in grid.values() for m in pair})
    probes, endpoints, rows = [], [], []
    initial = None
    for arm in ARMS:
        twins = []
        for assigned in ("A", "B"):
            net = RateNetwork(SIZE, seed)
            birth = network_hash(net)
            if initial is not None and birth != initial:
                raise ValueError("Initial networks differ")
            initial = birth
            other = "B" if assigned == "A" else "A"
            schedule = [other, assigned]*10 if arm == "balanced" else [assigned]*20
            stage(net, schedule, arm != "fixed")
            endpoint = network_hash(net)
            washout = stage(net, ["off"]*20, False)
            responses = {m: probe(net, m) for m in distinct}
            twins.append(responses)
            if network_hash(net) != endpoint or (arm == "fixed" and endpoint != birth):
                raise ValueError("Frozen weights changed")
            key = dict(seed=seed, arm=arm, assigned=assigned)
            weights = [w for edges in net.incoming for w in edges.values()]
            endpoints.append(dict(**key, birth=birth, endpoint=endpoint, washout=washout["final_mean"],
                                  weight_cap=weights.count(0.3)/len(weights)))
            probes.extend(dict(**key, mask=" ".join(map(str, m)), response=v) for m,v in responses.items())
        if arm == "fixed" and twins[0] != twins[1]:
            raise ValueError("Fixed twins differ")
        for k in range(9):
            pairs = [grid[k, offset] for offset in range(8)]
            a, b = [fmean(r[x]-r[y] for x,y in pairs) for r in twins]
            rows.append(dict(seed=seed, arm=arm, retained=k, preference_A=a, preference_B=b, effect=(a-b)/2))
    return probes, endpoints, rows


def summarize(rows):
    lookup = {(r["seed"], r["retained"], r["arm"]): r["effect"] for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    rng = random.Random(917)
    samples = [[rng.choice(seeds) for _ in seeds] for _ in range(10000)]
    result = []
    for k in range(9):
        delta = {s: lookup[s,k,"adaptive"] - lookup[s,k,"balanced"] for s in seeds}
        draws = sorted(fmean(delta[s] for s in sample) for sample in samples)
        result.append(dict(retained=k, estimate=fmean(delta.values()),
                           low=percentile(draws, 0.025), high=percentile(draws, 0.975),
                           adjusted_low=percentile(draws, 0.003125), adjusted_high=percentile(draws, 0.996875)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new directory")
    probes, endpoints, effects = [], [], []
    for seed in range(288, 352):
        scores, networks, pairs = run_seed(seed)
        probes.extend(scores)
        endpoints.extend(networks)
        effects.extend(pairs)
    summary = summarize(effects)
    out.mkdir(parents=True)
    root = Path(__file__).resolve().parent.parent
    files = [Path(__file__), root/"genesis/retention.py", root/"genesis/simulation.py", root/"experiments/protocols/005.md"]
    for name, rows in (("probes", probes), ("endpoints", endpoints), ("pairs", effects), ("summary", summary)):
        path = out/(name+".csv")
        with path.open("x", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        files.append(path)
    manifest = dict(protocol="005", python=platform.python_version(), seeds=list(range(288,352)),
                    half_overlap_supported=summary[4]["low"] > 0,
                    weakest_detected=min((r["retained"] for r in summary if r["adjusted_low"] > 0), default=None),
                    hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
