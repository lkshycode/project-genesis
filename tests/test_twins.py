import unittest
from genesis.twins import classify, run_seed, wilson


class TwinTests(unittest.TestCase):
    def test_shift_is_distinct_from_reversal(self):
        self.assertEqual(classify(0.4, 0.1), "both_A")
        self.assertEqual(classify(0.1, -0.1), "aligned")
        self.assertEqual(classify(-0.1, 0.1), "opposed")
        self.assertEqual(classify(0, -0.1), "tie")
        self.assertLess(wilson(32, 64)[0], 0.5)

    def test_pairing_and_frozen_control(self):
        probes, endpoints, pairs = run_seed(500)
        self.assertEqual(len(probes), 60)
        self.assertEqual(len({r["birth"] for r in endpoints}), 1)
        self.assertEqual(next(r["effect"] for r in pairs if r["arm"] == "fixed"), 0)
