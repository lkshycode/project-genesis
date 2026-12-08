"""Paired frozen-network assay for the GENESIS Phase 0 model."""
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from genesis import CONDITIONS, Genome, Organism, digest


POSITIONS = 4
DEVELOPMENT_TICKS = 480
ASSAY_TICKS = 240


def trial_body(developed, seed, trial):
    # Distinct seed domains for development, assay noise, and ring rotation.
    body = Organism(developed.g, [seed, 1, trial])
    phase = np.random.default_rng([seed, 2]).random()
    body.position = (phase + trial / POSITIONS) % 1
    body.weights[:] = developed.weights
    body.targets[:] = developed.targets
    return body


def evaluate(developed, seed, trial):
    body = trial_body(developed, seed, trial)
    start = body.position
    energy_sum = 0.0
    intake = 0.0
    cost = 0.0
    for _ in range(ASSAY_TICKS):
        row = body.step(False, False)
        energy_sum += body.energy
        intake += row["intake"]
        cost += row["cost"]
        if body.energy == 0:
            break
    return dict(trial=trial, start_position=start, ticks=body.tick,
                mean_energy=energy_sum / ASSAY_TICKS, final_energy=body.energy,
                intake=intake, cost=cost)


def run_seed(seed, degree):
    rows = []
    for condition, switches in CONDITIONS.items():
        body = Organism(Genome(degree=degree), seed)
        birth = digest(body.targets, body.weights)
        for _ in range(DEVELOPMENT_TICKS):
            body.step(*switches)
            if body.energy == 0:
                break
        endpoint = digest(body.targets, body.weights)
        for trial in range(POSITIONS):
            rows.append(dict(seed=seed, degree=degree, condition=condition,
                             birth_network=birth, developed_network=endpoint,
                             development_ticks=body.tick, development_energy=body.energy,
                             **evaluate(body, seed, trial)))
    return rows


def summarize(rows):
    results = []
    for degree in sorted({row["degree"] for row in rows}):
        subset = [row for row in rows if row["degree"] == degree]
        seeds = sorted({row["seed"] for row in subset})
        means = {(seed, condition): np.mean([r["mean_energy"] for r in subset
                 if r["seed"] == seed and r["condition"] == condition])
                 for seed in seeds for condition in CONDITIONS}
        draws = np.random.default_rng(917).integers(len(seeds), size=(10000, len(seeds)))
        for condition in CONDITIONS:
            values = np.array([means[seed, condition] for seed in seeds])
            delta = values - [means[seed, "frozen"] for seed in seeds]
            low, high = np.percentile(delta[draws].mean(axis=1), [2.5, 97.5])
            results.append(dict(degree=degree, condition=condition, seeds=len(seeds),
                                mean_energy=values.mean(), delta_vs_frozen=delta.mean(),
                                bootstrap_low=low, bootstrap_high=high,
                                seeds_above_frozen=int((delta > 0).sum())))
    return results


def write_rows(path, rows):
    with path.open("x", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=16, help="count starting at seed 0")
    args = parser.parse_args()
    if args.seeds < 2 or args.out.exists():
        parser.error("Use at least two seeds and a new output directory")
    args.out.mkdir(parents=True)
    rows = []
    for seed in range(args.seeds):
        for degree in (12, 64):
            rows.extend(run_seed(seed, degree))
    write_rows(args.out / "trials.csv", rows)
    write_rows(args.out / "summary.csv", summarize(rows))
    files = [Path(__file__), Path(__file__).with_name("genesis.py"),
             args.out / "trials.csv", args.out / "summary.csv"]
    manifest = dict(python=platform.python_version(), numpy=np.__version__,
                    seeds=list(range(args.seeds)), degrees=[12, 64], trials_per_network=POSITIONS,
                    development_ticks=DEVELOPMENT_TICKS, assay_ticks=ASSAY_TICKS,
                    hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
