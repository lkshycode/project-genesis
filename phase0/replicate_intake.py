"""Run the pre-specified fresh-seed replication in protocol 003."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from assay import write_rows
from calibrated_transfer import run_seed, summarize


SEEDS = range(160, 224)
DEGREES = (12, 64)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new directory")
    out.mkdir(parents=True)
    trials = [r for seed in SEEDS for degree in DEGREES for r in run_seed(seed, degree)]
    summary = summarize(trials)
    if any(r["delta"] != 0 for r in summary if r["contrast"] == "frozen"):
        raise RuntimeError("Frozen-history control differed across habitats")
    write_rows(out / "trials.csv", trials)
    write_rows(out / "summary.csv", summary)
    source = Path(__file__).resolve().parent
    files = [source / name for name in ("genesis.py", "assay.py", "weight_assay.py",
             "habitat_assay.py", "calibration_assay.py", "calibrated_transfer.py", "replicate_intake.py")]
    files.extend([source.parent / "experiments/protocols/003.md", out / "trials.csv", out / "summary.csv"])
    primary = next(r for r in summary if r["degree"] == 64 and r["metric"] == "shift_minus_sham_gain"
                   and r["contrast"] == "weights_minus_structure")
    manifest = dict(protocol="003", baseline_commit="062fbbc152ab7015af3ed946c580684994a81196",
                    seeds=list(SEEDS), degrees=DEGREES, primary=primary,
                    decision=("positive replication" if primary["low"] > 0 else
                              "opposite direction" if primary["high"] < 0 else "inconclusive"),
                    python=platform.python_version(), numpy=np.__version__,
                    hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(manifest["decision"], primary)


if __name__ == "__main__":
    main()
