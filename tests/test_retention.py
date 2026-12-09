import unittest
from unittest.mock import patch

from genesis.retention import DRIVES, READOUT, SIZE, exposure, run_seed, stage
from genesis.simulation import RateNetwork


class RetentionTests(unittest.TestCase):
    def test_balanced_exposure_and_counterbalancing(self):
        trained = [exposure(seed, "adaptive")[0] for seed in range(30)]
        self.assertEqual(trained.count("A"), 15)
        for seed in (100, 101, 102, 103):
            balanced = exposure(seed, "balanced")
            self.assertEqual((balanced.count("A"), balanced.count("B")), (10, 10))
            self.assertEqual(exposure(seed, "fixed"), exposure(seed, "adaptive"))
        self.assertEqual(sum(DRIVES["A"]), sum(DRIVES["B"]))
        self.assertTrue(all(a*b == 0 for a, b in zip(DRIVES["A"], DRIVES["B"])))

    def test_readout_excludes_both_driven_groups(self):
        net = RateNetwork(SIZE, 100)
        net.incoming = [{} for _ in range(SIZE)]
        trace = []
        stage(net, ["B"] * 5, False, trace)
        self.assertGreater(max(net.activity[:READOUT]), 0)
        self.assertTrue(all(r["response"] == 0 for r in trace))

    def test_probe_resets_and_pairing(self):
        def check(net, schedule, plastic, probes=None):
            if probes is not None:
                self.assertFalse(any(net.activity))
                self.assertFalse(plastic)
            return stage(net, schedule, plastic, probes)

        with patch("genesis.retention.stage", side_effect=check):
            trace, diagnostics, result = run_seed(100)
        self.assertEqual(len(trace), 30)
        self.assertEqual(len({r["birth"] for r in diagnostics}), 1)
        self.assertTrue(all(r["endpoint"] == r["birth"] for r in diagnostics if r["arm"] == "fixed"))
        self.assertEqual(result["primary"], result["adaptive"] - result["fixed"])
