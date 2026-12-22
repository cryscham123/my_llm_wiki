"""Reproduce the historical exercise without importing robot software."""
import unittest

from tools import wiki


class SmartFactoryTest(unittest.TestCase):
    def test_independent_evidence_paths(self):
        graph = wiki.load(wiki.ROOT)
        self.assertEqual(wiki.impact(graph, ["S-101"]) & {"K-101", "D-101", "K-102", "D-102"},
                         {"K-101", "D-101"})
        self.assertEqual(wiki.impact(graph, ["S-102"]) & {"K-101", "D-101", "K-102", "D-102"},
                         {"K-102", "D-102"})
