import unittest

from genesis.simulation import RateNetwork, smoke_run


class SimulationTests(unittest.TestCase):
    def test_seed_reproduces_smoke_run(self):
        first = smoke_run(7, plasticity=True)
        self.assertEqual(first, smoke_run(7, plasticity=True))
        self.assertEqual(first["kind"], "synthetic_smoke_test")

    def test_fixed_control_and_adaptive_run(self):
        fixed = smoke_run(7, plasticity=False)
        adaptive = smoke_run(7, plasticity=True)
        self.assertEqual(fixed["edges"], adaptive["edges"])
        self.assertEqual(fixed["total_absolute_weight_change"], 0.0)
        self.assertGreater(adaptive["total_absolute_weight_change"], 0.0)

    def test_updates_preserve_topology_and_bounds(self):
        network = RateNetwork(128, seed=7)
        topology = [set(edges) for edges in network.incoming]
        for _ in range(100):
            network.step([1.0] * 128, plasticity=True)
        self.assertEqual(topology, [set(edges) for edges in network.incoming])
        self.assertTrue(all(0.0 <= rate <= 1.0 for rate in network.activity))
        self.assertTrue(all(
            0.0 <= weight <= 0.3
            for edges in network.incoming for weight in edges.values()
        ))
