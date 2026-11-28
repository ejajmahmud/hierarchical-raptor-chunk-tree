import unittest
from hierarchical_raptor_chunk_tree import RaptorTreeIndex


class TestHierarchicalRaptorChunkTree(unittest.TestCase):
    def test_tree_levels_and_budgeted_retrieval(self):
        idx = RaptorTreeIndex(branch_factor=2)
        nodes = idx.build([
            "Kubernetes pods run containers.",
            "Helm charts package Kubernetes manifests.",
            "SQLite stores local episodic memory.",
            "PostgreSQL handles transactional workloads.",
        ])
        levels = {n.level for n in nodes}
        self.assertEqual(levels, {0, 1, 2})
        hits = idx.retrieve("Kubernetes Helm manifests", max_tokens=150, top_k=3)
        self.assertGreaterEqual(len(hits), 1)
        self.assertLessEqual(sum(h.tokens for h in hits), 150)


if __name__ == "__main__":
    unittest.main()
