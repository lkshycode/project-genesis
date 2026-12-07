import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from genesis import CONDITIONS, Genome, Organism, experiment


class DevelopmentTests(unittest.TestCase):
    def test_degree_and_graph_invariants(self):
        for k in (8, 12, 16, 64):
            o = Organism(Genome(degree=k), 5)
            for _ in range(100):
                o.step(True, True)
            self.assertEqual(o.targets.shape, (128, k))
            self.assertFalse(np.any(o.targets == np.arange(128)[:, None]))
            self.assertTrue(np.all(np.diff(np.sort(o.targets), axis=1) > 0))
            self.assertTrue(np.all(np.abs(o.weights) <= 1))

    def test_endogenous_activity(self):
        o = Organism(Genome(), 20)
        o.neural_step((0, 0, 0), False)
        self.assertGreater(np.abs(o.activity).mean(), 0)

    def test_experience_changes_weights(self):
        a, b = [Organism(Genome(), 42) for _ in range(2)]
        for _ in range(20):
            a.neural_step((0, 0, 0), True)
            b.neural_step((1, -1, 0), True)
        self.assertFalse(np.array_equal(a.weights, b.weights))

    def test_factorial_controls(self):
        for plastic, structural in CONDITIONS.values():
            o = Organism(Genome(), 11)
            targets, weights = o.targets.copy(), o.weights.copy()
            for _ in range(o.g.turnover_period):
                row = o.step(plastic, structural)
            retained = targets == o.targets
            self.assertEqual(np.count_nonzero(~retained), row["grown"])
            self.assertEqual(bool(row["pruned"]), structural)
            self.assertEqual(bool(np.any(o.weights[retained] != weights[retained])), plastic)

    def test_budget_and_low_energy_gate(self):
        o = Organism(Genome(turnover_period=1), 9)
        o.energy = 0.05
        row = o.step(True, True)
        self.assertEqual(row["grown"], 0)
        self.assertAlmostEqual(o.energy, 0.05 + row["intake"] - row["cost"])
        o.energy = 0
        with self.assertRaises(RuntimeError):
            o.step(True, True)

    def test_replay_and_seed_sensitivity(self):
        with TemporaryDirectory() as tmp:
            runs = []
            for index, seed in enumerate((17, 17, 18)):
                path = Path(tmp) / str(index)
                path.mkdir()
                runs.append(experiment(path, Genome(), seed, 60, "developing"))
            self.assertEqual(runs[0], runs[1])
            self.assertNotEqual(runs[0]["trace_sha256"], runs[2]["trace_sha256"])


if __name__ == "__main__":
    unittest.main()
