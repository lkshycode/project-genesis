"""Cross developmental and evaluation habitats in matched single-organism trials."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from assay import ASSAY_TICKS, DEVELOPMENT_TICKS, POSITIONS, write_rows
from genesis import Genome, Organism, digest
from weight_assay import budget_trial


SEEDS = range(80, 96)
HABITATS = ("stable", "shifting")
BLOCK = 60


class HabitatOrganism(Organism):
    def __init__(self, genome, seed, habitat):
        if habitat not in HABITATS:
            raise ValueError("Unknown habitat")
        super().__init__(genome, seed)
        self.habitat = habitat

    def field(self, position):
        # step() increments tick before all sensor and intake samples.
        block = max(self.tick - 1, 0) // BLOCK
        shift = 0.5 if self.habitat == "shifting" and block % 2 else 0.0
        return super().field(position - shift)


def reset_trial(source, seed, trial, habitat):
    body = HabitatOrganism(source.g, [seed, 1, trial], habitat)
    body.position = (np.random.default_rng([seed, 2]).random() + trial / POSITIONS) % 1
    body.targets[:] = source.targets
    body.weights[:] = source.weights
    return body


def run_seed(seed, degree):
    rows = []
    for development in HABITATS:
        for arm in ("developing", "frozen"):
            body = HabitatOrganism(Genome(degree=degree), seed, development)
            birth = digest(body.targets, body.weights)
            grown = 0
            for _ in range(DEVELOPMENT_TICKS):
                step = body.step(arm == "developing", arm == "developing")
                grown += step["grown"]
                if body.energy == 0:
                    break
            endpoint = digest(body.targets, body.weights)
            for evaluation in HABITATS:
                for trial in range(POSITIONS):
                    fresh = reset_trial(body, seed, trial, evaluation)
                    rows.append(dict(seed=seed, degree=degree, arm=arm, development=development,
                                     evaluation=evaluation, trial=trial, birth_network=birth,
                                     endpoint=endpoint, development_ticks=body.tick,
                                     development_energy=body.energy, grown=grown,
                                     **budget_trial(fresh, ASSAY_TICKS)))
    return rows


def comparisons(rows):
    result = []
    for degree in sorted({r["degree"] for r in rows}):
        for arm in ("developing", "frozen"):
            groups = {}
            for r in rows:
                if r["degree"] == degree and r["arm"] == arm:
                    groups.setdefault((r["seed"], r["development"], r["evaluation"]), []).append(r["mean_energy"])
            seeds = sorted({s for s, _, _ in groups})
            draws = np.random.default_rng(917).integers(len(seeds), size=(10000, len(seeds)))
            deltas = {env: np.array([np.mean(groups[s, "shifting", env])
                                     - np.mean(groups[s, "stable", env]) for s in seeds])
                      for env in HABITATS}
            deltas["interaction"] = deltas["shifting"] - deltas["stable"]
            for contrast, delta in deltas.items():
                low, high = np.percentile(delta[draws].mean(axis=1), [2.5, 97.5])
                result.append(dict(degree=degree, arm=arm, contrast=contrast, delta=delta.mean(),
                                   low=low, high=high, seeds_above=int((delta > 0).sum())))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new output directory")
    out.mkdir(parents=True)
    rows = [r for seed in SEEDS for degree in (12, 64) for r in run_seed(seed, degree)]
    write_rows(out / "trials.csv", rows)
    write_rows(out / "summary.csv", comparisons(rows))
    files = [Path(__file__).with_name(n) for n in ("genesis.py", "assay.py", "weight_assay.py", "habitat_assay.py")]
    files.extend([out / "trials.csv", out / "summary.csv"])
    manifest = dict(seeds=list(SEEDS), degrees=[12, 64], habitats=HABITATS, block_ticks=BLOCK,
                    development_ticks=DEVELOPMENT_TICKS, assay_ticks=ASSAY_TICKS, starts=POSITIONS,
                    primary_degree=12, primary_contrast="interaction", outcome="mean_energy",
                    bootstrap_seed=917, bootstrap_samples=10000, python=platform.python_version(),
                    numpy=np.__version__, hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
