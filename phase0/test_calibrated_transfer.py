import unittest

from calibrated_transfer import PRE, SHIFT, ProbeBody, evaluate
from genesis import Genome, Organism, digest


class CalibratedTransferTests(unittest.TestCase):
    def test_clamp_and_recurrent_state(self):
        source = Organism(Genome(), 144)
        body = ProbeBody(source, 144, 0, SHIFT)
        network = digest(body.targets, body.weights)
        for _ in range(PRE):
            self.assertEqual(body.step(False, False)["displacement"], 0)
        self.assertTrue(body.activity[:-4].any())
        self.assertNotEqual(body.step(False, False)["displacement"], 0)
        self.assertEqual(network, digest(body.targets, body.weights))

    def test_sham_and_adverse_pairs(self):
        source = Organism(Genome(), 145)
        active = [evaluate(source, 145, i, SHIFT) for i in range(4)]
        sham = [evaluate(source, 145, i, 0) for i in range(4)]
        self.assertEqual(sum(r["harmed"] for r in active), 2)
        self.assertFalse(any(r["harmed"] for r in sham))
        for a, b in zip(active, sham):
            self.assertEqual((a["pre_intake"], a["start"]), (b["pre_intake"], b["start"]))
