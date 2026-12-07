"""GENESIS Phase 0. All organism inputs are local numeric measurements."""
import argparse
import csv
import hashlib
import json
import platform
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Genome:
    neurons: int = 128
    degree: int = 12
    leak: float = 0.35
    noise: float = 0.18
    learning_rate: float = 0.014
    turnover_period: int = 24
    growth_threshold: float = 0.15

    def __post_init__(self):
        if not 2 <= self.degree <= self.neurons - 2 or self.neurons < 16:
            raise ValueError("Require at least 16 neurons and spare wiring targets")
        if not (0 < self.leak <= 1 and self.noise >= 0 and self.learning_rate >= 0
                and self.turnover_period >= 1 and 0 <= self.growth_threshold <= 1):
            raise ValueError("Invalid developmental parameters")


CONDITIONS = {
    "developing": (True, True),
    "fixed_topology": (True, False),
    "structure_only": (False, True),
    "frozen": (False, False),
}


class Organism:
    def __init__(self, genome, seed):
        self.g = genome
        birth, noise, growth, world = np.random.SeedSequence(seed).spawn(4)
        rng = np.random.default_rng(birth)
        self.noise = np.random.default_rng(noise)
        self.growth = np.random.default_rng(growth)
        n, k = genome.neurons, genome.degree
        ranks = rng.random((n, n))
        np.fill_diagonal(ranks, np.inf)
        self.targets = ranks.argsort(axis=1)[:, :k].copy()
        self.weights = np.take_along_axis(rng.uniform(-0.8, 0.8, (n, n)),
                                          self.targets, axis=1)
        self.use = np.zeros((n, k))
        self.activity = np.zeros(n)
        self.energy = 0.65
        self.position = float(np.random.default_rng(world).random())
        self.tick = 0

    def field(self, position):
        return 0.5 + 0.5 * np.cos(2 * np.pi * position)

    def neural_step(self, senses, plastic):
        g = self.g
        previous = self.activity
        currents = np.bincount(self.targets.ravel(),
                               weights=(previous[:, None] * self.weights).ravel(),
                               minlength=g.neurons) / np.sqrt(g.degree)
        currents[:6] += np.repeat(senses, 2)
        currents += self.noise.normal(0, g.noise, g.neurons)
        self.activity = previous + g.leak * (np.tanh(currents) - previous)
        post = self.activity[self.targets]
        pairing = previous[:, None] * post
        self.use += 0.06 * (np.abs(pairing) - self.use)
        if plastic:
            self.weights += g.learning_rate * (pairing - post**2 * self.weights)
            np.clip(self.weights, -1, 1, out=self.weights)

    def remodel(self):
        # Replace one low-use contact per sampled source, within its wiring budget.
        count = max(1, self.g.neurons // 16)
        rows = self.growth.choice(self.g.neurons, count, replace=False)
        for row in rows:
            slot = self.use[row].argmin()
            allowed = np.ones(self.g.neurons, dtype=bool)
            allowed[self.targets[row]] = False
            allowed[row] = False
            self.targets[row, slot] = self.growth.choice(np.flatnonzero(allowed))
            self.weights[row, slot] = self.growth.uniform(-0.2, 0.2)
            self.use[row, slot] = 0
        return count

    def step(self, plastic, structural):
        if self.energy <= 0:
            raise RuntimeError("Organism exhausted")
        self.tick += 1
        left = self.field(self.position - 0.04)
        right = self.field(self.position + 0.04)
        self.neural_step((2 * left - 1, 2 * right - 1, 2 * self.energy - 1), plastic)
        motor = self.activity[-4:-2].mean() - self.activity[-2:].mean()
        displacement = 0.025 * motor * self.energy
        self.position = (self.position + displacement) % 1
        intake = 0.0025 * self.field(self.position)
        activity = np.abs(self.activity).mean()
        cost = 0.001 + 0.001 * activity + 0.035 * abs(displacement)
        changes = 0
        if (structural and self.tick % self.g.turnover_period == 0
                and self.energy - cost + intake > self.g.growth_threshold):
            changes = self.remodel()
            cost += changes * 0.00004
        self.energy = float(np.clip(self.energy + intake - cost, 0, 1))
        return dict(tick=self.tick, position=self.position, energy=self.energy,
                    mean_abs_activity=activity, displacement=displacement,
                    intake=intake, cost=cost, pruned=changes, grown=changes)


def digest(*arrays):
    h = hashlib.sha256()
    for array in arrays:
        h.update(array.tobytes())
    return h.hexdigest()


def experiment(directory, genome, seed, steps, condition):
    organism = Organism(genome, seed)
    initial_targets = organism.targets.copy()
    initial_weights = organism.weights.copy()
    start = digest(initial_targets, initial_weights)
    trace = directory / f"d{genome.degree}_{condition}.csv"
    grown = 0
    with trace.open("x", newline="") as stream:
        for tick in range(steps):
            row = organism.step(*CONDITIONS[condition])
            if tick == 0:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)
            grown += row["grown"]
            if organism.energy == 0:
                break
    same = initial_targets == organism.targets
    return dict(condition=condition, genome=asdict(genome), initial_network=start,
                final_network=digest(organism.targets, organism.weights),
                ticks=organism.tick, energy=organism.energy, grown=grown, pruned=grown,
                mean_abs_weight_change_same_target=float(np.abs(
                    organism.weights[same] - initial_weights[same]).mean()) if same.any() else None,
                trace=trace.name, trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new experiment directory")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--steps", type=int, default=480)
    parser.add_argument("--degrees", type=int, nargs="+", default=[12, 64])
    args = parser.parse_args()
    if args.steps < 1 or args.seed < 0 or len(set(args.degrees)) != len(args.degrees):
        parser.error("Use positive steps, a nonnegative seed, and distinct degrees")
    genomes = [Genome(degree=k) for k in args.degrees]
    if args.out.exists():
        parser.error("Choose a new output directory")
    args.out.mkdir(parents=True)
    runs = [experiment(args.out, g, args.seed, args.steps, name)
            for g in genomes for name in CONDITIONS]
    manifest = dict(seed=args.seed, requested_steps=args.steps, python=platform.python_version(),
                    numpy=np.__version__, source_sha256=hashlib.sha256(
                        Path(__file__).read_bytes()).hexdigest(), runs=runs)
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    for run in runs:
        print(f"d={run['genome']['degree']:2} {run['condition']:15} "
              f"ticks={run['ticks']} energy={run['energy']:.6f} replacements={run['grown']}")


if __name__ == "__main__":
    main()
