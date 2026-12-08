"""Frozen-network transfer test at the independently calibrated shift and window."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from assay import DEVELOPMENT_TICKS, POSITIONS, write_rows
from calibration_assay import PRE, TOL
from genesis import CONDITIONS, Genome, Organism, digest
from habitat_assay import HABITATS, HabitatOrganism


SEEDS = range(144, 160)
SHIFT = 1/32
WINDOW = 40


class ProbeBody(Organism):
    def __init__(self, source, seed, index, signed_shift):
        super().__init__(source.g, [seed, 1, index])
        self.position = (np.random.default_rng([seed, 2]).random() + index / POSITIONS) % 1
        self.shift = signed_shift
        self.weights[:] = source.weights
        self.targets[:] = source.targets

    def field(self, position):
        return super().field(position - (self.shift if self.tick > PRE else 0))

    def neural_step(self, senses, plastic):
        super().neural_step(senses, plastic)
        if self.tick <= PRE:
            self.activity[-4:] = 0  # Clamp motor cells during the matched pre-shift baseline.


def evaluate(source, seed, index, distance):
    # Opposite starting positions receive the same sign, giving one adverse shift per pair.
    sign = int(np.random.default_rng([seed, 4, index % 2]).choice([-1, 1]))
    body = ProbeBody(source, seed, index, sign * distance)
    start = body.position
    baseline = np.mean([body.step(False, False)["intake"] for _ in range(PRE)])
    intake, energy = [], []
    for _ in range(WINDOW):
        row = body.step(False, False)
        intake.append(row["intake"])
        energy.append(row["energy"])
    stationary = 0.0025 * body.field(start)
    hits = np.flatnonzero(np.array(intake) >= baseline - TOL)
    return dict(distance=distance, direction=sign, start=start, pre_intake=baseline,
                stationary_intake=stationary, harmed=int(stationary < baseline - TOL),
                delay=int(hits[0]) if hits.size else WINDOW, gain=np.mean(intake)-stationary,
                mean_energy=np.mean(energy))


def run_seed(seed, degree):
    rows = []
    for history in HABITATS:
        for arm, flags in CONDITIONS.items():
            body = HabitatOrganism(Genome(degree=degree), seed, history)
            for _ in range(DEVELOPMENT_TICKS):
                body.step(*flags)
                if body.energy == 0:
                    break
            endpoint = digest(body.targets, body.weights)
            for index in range(POSITIONS):
                for distance in (0, SHIFT):
                    rows.append(dict(seed=seed, degree=degree, history=history, arm=arm, start_index=index,
                                     endpoint=endpoint, development_ticks=body.tick,
                                     **evaluate(body, seed, index, distance)))
    return rows


def summarize(rows):
    result = []
    for degree in (12, 64):
        groups = {}
        for r in rows:
            if r["degree"] == degree:
                groups.setdefault((r["seed"], r["arm"], r["history"]), []).append(r)
        seeds = sorted({key[0] for key in groups})
        draws = np.random.default_rng(917).integers(len(seeds), size=(10000, len(seeds)))
        means = {}
        for key, group in groups.items():
            adverse = [r for r in group if r["harmed"]]
            if len(adverse) != 2:
                raise ValueError("Expected two matched adverse starts per seed")
            shifted = [r["gain"] for r in group if r["distance"]]
            sham = [r["gain"] for r in group if not r["distance"]]
            means[key] = np.array([np.mean([r["delay"] for r in adverse]), np.mean(shifted) - np.mean(sham)])
        effects = {a: np.array([means[s, a, "shifting"] - means[s, a, "stable"] for s in seeds])
                   for a in CONDITIONS}
        effects["weights_minus_structure"] = effects["fixed_topology"] - effects["structure_only"]
        for arm, delta in effects.items():
            low, high = np.percentile(delta[draws].mean(axis=1), (2.5, 97.5), axis=0)
            for col, metric in enumerate(("adverse_delay", "shift_minus_sham_gain")):
                result.append(dict(degree=degree, contrast=arm, metric=metric,
                                   delta=delta[:, col].mean(), low=low[col], high=high[col]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new directory")
    out.mkdir(parents=True)
    rows = [r for seed in SEEDS for degree in (12, 64) for r in run_seed(seed, degree)]
    write_rows(out / "trials.csv", rows)
    write_rows(out / "summary.csv", summarize(rows))
    files = [Path(__file__).with_name(n) for n in ("genesis.py", "assay.py", "habitat_assay.py",
             "weight_assay.py", "calibration_assay.py", "calibrated_transfer.py")]
    files.extend([out / "trials.csv", out / "summary.csv"])
    manifest = dict(seeds=list(SEEDS), degrees=[12, 64], shift=SHIFT, window=WINDOW, pre=PRE,
                    primary_degree=12, primary_metric="adverse_delay", primary_contrast="weights_minus_structure",
                    bootstrap_samples=10000, bootstrap_seed=917, numpy=np.__version__,
                    python=platform.python_version(), hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
