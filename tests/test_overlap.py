import unittest
from collections import Counter

from genesis.overlap import masks, probe
from genesis.simulation import RateNetwork
from genesis.retention import network_hash


class OverlapTests(unittest.TestCase):
    def test_balanced_masks(self):
        grid = masks(900)
        for k in range(9):
            counts = Counter()
            for j in range(8):
                a,b = map(set, grid[k,j])
                self.assertEqual((len(a),len(b),len(a & b)), (8,8,8-k))
                self.assertEqual(a & b, {i for i in a if i >= 16})
                counts.update(a)
            self.assertEqual([counts[i] for i in range(8)], [k]*8)
            self.assertEqual([counts[i] for i in range(16,24)], [8-k]*8)

    def test_reset_frozen_and_indirect_readout(self):
        net = RateNetwork(128, 900)
        mask = masks(900)[4,0][0]
        initial = network_hash(net)
        first = probe(net, mask)
        self.assertEqual(first, probe(net, mask))
        self.assertEqual(network_hash(net), initial)
        net.incoming = [{} for _ in net.incoming]
        self.assertEqual(probe(net, mask), 0)
