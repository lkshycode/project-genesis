"""A synthetic rate-network smoke test for Project GENESIS."""

import argparse
import json
import random


class RateNetwork:
    """Sparse positive weights with optional bounded co-activity updates."""

    def __init__(self, size: int, seed: int) -> None:
        rng = random.Random(seed)
        self.activity = [0.0] * size
        self.incoming = [
            {
                source: rng.uniform(0.05, 0.25)
                for source in range(size)
                if source != target and rng.random() < 0.04
            }
            for target in range(size)
        ]

    def step(self, drive: list[float], *, plasticity: bool) -> None:
        previous = self.activity
        self.activity = [
            min(1.0, max(0.0, external + 0.2 * previous[target] + sum(
                weight * previous[source] for source, weight in edges.items()
            )))
            for target, (external, edges) in enumerate(
                zip(drive, self.incoming, strict=True)
            )
        ]
        if plasticity:
            for target, edges in enumerate(self.incoming):
                for source, weight in edges.items():
                    change = 0.02 * (previous[source] * self.activity[target] - 0.01 * weight)
                    edges[source] = min(0.3, max(0.0, weight + change))


def smoke_run(seed: int, *, plasticity: bool) -> dict:
    network = RateNetwork(size=128, seed=seed)
    initial = [edges.copy() for edges in network.incoming]
    drive = [0.8 if index < 8 else 0.0 for index in range(128)]
    for _ in range(20):
        network.step(drive, plasticity=plasticity)

    changes = [
        abs(weight - before[source])
        for before, after in zip(initial, network.incoming, strict=True)
        for source, weight in after.items()
    ]
    return {
        "kind": "synthetic_smoke_test",
        "seed": seed,
        "plasticity": plasticity,
        "units": len(network.activity),
        "edges": len(changes),
        "mean_activity": sum(network.activity) / len(network.activity),
        "total_absolute_weight_change": sum(changes),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fixed", action="store_true", help="disable weight updates")
    args = parser.parse_args()
    print(json.dumps(smoke_run(args.seed, plasticity=not args.fixed), indent=2))


if __name__ == "__main__":
    main()
