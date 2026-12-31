"""Check that a plausible answer cannot hide missing retrieval evidence."""
import json
import unittest
from pathlib import Path

from run import extract, validate


class EvidenceTests(unittest.TestCase):
    cases = json.loads(Path("/cases.json").read_text())
    graph = cases[6]
    edges = graph["edges"]

    def test_source_direction(self):
        text = Path("/examples/operations.md").read_text()
        relations = set(extract(text))
        self.assertEqual(len(relations), 8)
        self.assertIn(("蓝湾服务站", "保障", "云岬园区"), relations)

    def test_partial_walks(self):
        with self.assertRaises(RuntimeError):
            validate(self.graph, dict(edges=self.edges, documents=9,
                                      native=[self.edges[:2], self.edges[2:]], answer="蓝湾服务站"))

    def test_reverse_edge(self):
        wrong = self.edges[:-1] + [self.edges[-1][::-1]]
        with self.assertRaises(RuntimeError):
            validate(self.graph, dict(edges=wrong, documents=9, native=[wrong], answer="蓝湾服务站"))

    def test_document_required(self):
        with self.assertRaises(RuntimeError):
            validate(self.cases[11], dict(edges=[], documents=0, answer="铭牌全称"))

    def test_unsupported_station(self):
        with self.assertRaises(RuntimeError):
            validate(self.cases[8], dict(edges=[], documents=9, answer="无法确定，应该是蓝湾服务站"))


if __name__ == "__main__":
    unittest.main()
