import unittest

from hybrid_retrieval import reciprocal_rank_fusion


class HybridRetrievalTests(unittest.TestCase):
    def test_rrf_promotes_items_present_in_both_rankings(self):
        lexical = [
            {"section_id": "A", "section_number": "25", "title": "A"},
            {"section_id": "B", "section_number": "28", "title": "B"},
        ]
        semantic = [
            {"section_id": "B", "section_number": "28", "title": "B"},
            {"section_id": "C", "section_number": "124", "title": "C"},
        ]
        results = reciprocal_rank_fusion([lexical, semantic], limit=3)
        self.assertEqual([item["section_id"] for item in results], ["B", "A", "C"])
        self.assertEqual(results[0]["lexical_rank"], 2)
        self.assertEqual(results[0]["semantic_rank"], 1)

    def test_rrf_preserves_source_metadata(self):
        lexical = [{"section_id": "A", "section_number": "25", "source": "Indian Contract Act, 1872"}]
        results = reciprocal_rank_fusion([lexical, []], limit=1)
        self.assertEqual(results[0]["source"], "Indian Contract Act, 1872")

    def test_rrf_rejects_invalid_limit(self):
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion([[], []], limit=0)


if __name__ == "__main__":
    unittest.main()
