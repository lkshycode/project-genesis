"""Held-out intervention on fixed-topology synaptic weights."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from assay import ASSAY_TICKS, DEVELOPMENT_TICKS, POSITIONS, trial_body, write_rows
from genesis import Genome, Organism, digest


FRACTIONS = (0.0, 0.5, 1.0)
SEEDS = range(32, 48)
METRICS = ("mean_energy", "intake_contribution", "spending_contribution", "clipping_contribution",
           "neural_spending", "movement_spending")


def budget_trial(body, ticks):
    starting_energy = body.energy
    starting_position = body.position
    intake = spending = clipping = energy_sum = 0.0
    neural_spending = movement_spending = 0.0
    for i in range(ticks):
        previous = body.energy
        row = body.step(False, False)
        # An increment at tick i influences every subsequent post-step energy.
        remaining = (ticks - i) / ticks
        intake += remaining * row["intake"]
        spending -= remaining * row["cost"]
        # Audit the frozen-body cost equation before attributing its components.
        neural = 0.001 * row["mean_abs_activity"]
        motion = 0.035 * abs(row["displacement"])
        if abs(row["cost"] - (0.001 + neural + motion)) > 1e-14:
            raise ValueError("Budget attribution differs from the simulator cost")
        neural_spending -= remaining * neural
        movement_spending -= remaining * motion
        expected = previous + row["intake"] - row["cost"]
        clipping += remaining * (body.energy - expected)
        energy_sum += body.energy
        if body.energy == 0:
            break
    return dict(start_position=starting_position, ticks=body.tick, mean_energy=energy_sum / ticks,
                start_energy=starting_energy, intake_contribution=intake,
                spending_contribution=spending, clipping_contribution=clipping,
                neural_spending=neural_spending, movement_spending=movement_spending)


def interventions(seed, degree):
    body = Organism(Genome(degree=degree), seed)
    birth = body.weights.copy()
    for _ in range(DEVELOPMENT_TICKS):
        body.step(True, False)
        if body.energy == 0:
            break
    developed = body.weights.copy()
    rows = []
    for fraction in FRACTIONS:
        if fraction == 0:
            body.weights[:] = birth
        elif fraction == 1:
            body.weights[:] = developed
        else:
            body.weights[:] = (1 - fraction) * birth + fraction * developed
        network = digest(body.targets, body.weights)
        for trial in range(POSITIONS):
            fresh = trial_body(body, seed, trial)
            rows.append(dict(seed=seed, degree=degree, trial=trial, fraction=fraction,
                             development_ticks=body.tick, network=network,
                             **budget_trial(fresh, ASSAY_TICKS)))
    return rows


def paired_summary(rows):
    result = []
    for degree in sorted({r["degree"] for r in rows}):
        groups = {}
        for row in rows:
            if row["degree"] == degree:
                groups.setdefault((row["seed"], row["fraction"]), []).append(
                    [row[field] for field in METRICS])
        seeds = sorted({seed for seed, _ in groups})
        draws = np.random.default_rng(917).integers(len(seeds), size=(10000, len(seeds)))
        for fraction in FRACTIONS[1:]:
            delta = np.array([np.mean(groups[seed, fraction], axis=0)
                              - np.mean(groups[seed, 0.0], axis=0) for seed in seeds])
            bounds = np.percentile(delta[draws].mean(axis=1), [2.5, 97.5], axis=0)
            for index, field in enumerate(METRICS):
                result.append(dict(degree=degree, fraction=fraction, metric=field,
                                   delta_vs_birth=delta[:, index].mean(),
                                   low=bounds[0, index], high=bounds[1, index],
                                   seeds_above_birth=int((delta[:, index] > 0).sum())))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    destination = parser.parse_args().out
    if destination.exists():
        parser.error("Choose a new directory")
    destination.mkdir(parents=True)
    rows = [row for seed in SEEDS for degree in (12, 64) for row in interventions(seed, degree)]
    write_rows(destination / "trials.csv", rows)
    write_rows(destination / "summary.csv", paired_summary(rows))
    files = [Path(__file__).with_name(name) for name in ("genesis.py", "assay.py", "weight_assay.py")]
    files.extend([destination / "trials.csv", destination / "summary.csv"])
    manifest = dict(seeds=list(SEEDS), degrees=[12, 64], fractions=FRACTIONS,
                    development_ticks=DEVELOPMENT_TICKS, assay_ticks=ASSAY_TICKS, starts=POSITIONS,
                    python=platform.python_version(), numpy=np.__version__,
                    hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
