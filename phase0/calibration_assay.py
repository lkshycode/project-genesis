"""Calibrate a single resource shift using scripted stationary and gradient controls."""
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from assay import POSITIONS, write_rows
from genesis import Genome, Organism


PRE = 5
WINDOWS = (20, 40, 80)
DISTANCES = (0, 1/32, 1/16, 1/8, 1/4, 1/2)
TOL = 1e-14  # Intake units, only for equality at unchanged positions.
REFERENCE = Path(__file__).parent / "first_run" / "d12_developing.csv"


def reference_motor():
    with REFERENCE.open(newline="") as stream:
        trace = list(csv.DictReader(stream))
    previous = np.array([0.65] + [float(r["energy"]) for r in trace[:-1]])
    distance = np.abs([float(r["displacement"]) for r in trace])
    return float(np.median(distance / (0.025 * previous)))


class ReferenceBody(Organism):
    def __init__(self, seed, start, shift, motor):
        super().__init__(Genome(), seed)
        self.position = start
        self.shift = shift
        self.motor = motor

    def field(self, position):
        return super().field(position - (self.shift if self.tick > PRE else 0))

    def neural_step(self, senses, plastic):
        # Both references are held still before the shift. Only local sensors guide movement.
        command = self.motor * np.sign(senses[1] - senses[0]) if self.tick > PRE else 0.0
        self.activity[-4:-2] = command / 2
        self.activity[-2:] = -command / 2


def trial(body):
    before = [body.step(False, False)["intake"] for _ in range(PRE)]
    target = float(np.mean(before))
    start = body.position
    intake, travel = [], []
    for _ in range(max(WINDOWS)):
        row = body.step(False, False)
        intake.append(row["intake"])
        travel.append(abs(row["displacement"]))
    stationary = 0.0025 * body.field(start)
    rows = []
    for window in WINDOWS:
        values = np.array(intake[:window])
        hits = np.flatnonzero(values >= target - TOL)
        rows.append(dict(window=window, pre_intake=target, stationary_intake=stationary,
                         initially_harmed=int(stationary < target - TOL),
                         delay=int(hits[0]) if hits.size else window,
                         movement_gain=float(values.mean() - stationary),
                         distance_traveled=sum(travel[:window])))
    return rows


def summarize(rows):
    results = []
    for split in ("selection", "validation"):
        for shift in DISTANCES:
            for window in WINDOWS:
                group = [r for r in rows if (r["split"], r["shift"], r["window"]) == (split, shift, window)]
                gains = {}
                for r in group:
                    gains.setdefault((r["seed"], r["policy"]), []).append(r["movement_gain"])
                seeds = sorted({s for s, _ in gains})
                delta = np.array([np.mean(gains[s, "gradient"]) - np.mean(gains[s, "stationary"]) for s in seeds])
                draws = np.random.default_rng(917).integers(len(seeds), size=(10000, len(seeds)))
                low, high = np.percentile(delta[draws].mean(axis=1), [2.5, 97.5])
                harmed = [r for r in group if r["policy"] == "gradient" and r["initially_harmed"]]
                delayed = sum(0 < r["delay"] < window for r in harmed)
                results.append(dict(split=split, shift=shift, window=window, harmed=len(harmed),
                                    intermediate=delayed, intermediate_fraction=delayed/len(harmed) if harmed else 0,
                                    gain_difference=delta.mean(), low=low, high=high))
    return results


def choose(summary):
    eligible = [r for r in summary if r["split"] == "selection" and r["shift"] > 0
                and r["intermediate_fraction"] >= 0.5 and r["low"] > 0]
    return min(eligible, key=lambda r: (r["window"], -r["shift"])) if eligible else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    out = parser.parse_args().out
    if out.exists():
        parser.error("Choose a new output directory")
    out.mkdir(parents=True)
    motor = reference_motor()
    rows = []
    for seed in range(112, 144):
        rotation = np.random.default_rng([seed, 2]).random()
        for index in range(POSITIONS):
            start = (rotation + index / POSITIONS) % 1
            direction = int(np.random.default_rng([seed, 4, index]).choice([-1, 1]))
            for shift in DISTANCES:
                for policy, amplitude in (("stationary", 0.0), ("gradient", motor)):
                    body = ReferenceBody(seed, start, direction * shift, amplitude)
                    for result in trial(body):
                        rows.append(dict(split="selection" if seed < 128 else "validation", seed=seed,
                                         start_index=index, position=start, direction=direction,
                                         shift=shift, policy=policy, **result))
    summaries = summarize(rows)
    choice = choose(summaries)
    write_rows(out / "windows.csv", rows)
    write_rows(out / "summary.csv", summaries)
    files = [Path(__file__), Path(__file__).with_name("genesis.py"), Path(__file__).with_name("assay.py"),
             REFERENCE, out / "windows.csv", out / "summary.csv"]
    manifest = dict(motor=motor, selection_seeds=[112, 127], validation_seeds=[128, 143],
                    windows=WINDOWS, distances=DISTANCES, pre_ticks=PRE, bootstrap_seed=917,
                    bootstrap_samples=10000, selected=None if choice is None else
                    dict(shift=choice["shift"], window=choice["window"]), python=platform.python_version(),
                    numpy=np.__version__, hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
