
import unittest

from retrieval import (
    LegalRetrievalError,
    format_retrieved_context,
    retrieve_legal_sections,
)


class LegalRetrievalTests(unittest.TestCase):

    def test_exact_section_25_lookup(self):
        results = retrieve_legal_sections(
            "Section 25 agreement without consideration",
            limit=5,
        )

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["section_number"], "25")
        self.assertEqual(
            results[0]["match_type"],
            "exact_section_reference",
        )

    def test_exact_section_28_lookup(self):
        results = retrieve_legal_sections(
            "Section 28 restraint of legal proceedings",
            limit=5,
        )

        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["section_number"], "28")

    def test_conceptual_legal_search(self):
        results = retrieve_legal_sections(
            "agreement without consideration",
            limit=5,
        )

        self.assertGreater(len(results), 0)

        section_numbers = {
            result["section_number"] for result in results
        }

        self.assertIn("25", section_numbers)

    def test_bailment_search(self):
        results = retrieve_legal_sections(
            "bailee duties and care of goods",
            limit=5,
        )

        self.assertGreater(len(results), 0)

        section_numbers = {
            result["section_number"] for result in results
        }

        self.assertTrue(
            section_numbers.intersection(
                {"151", "152", "160", "161"}
            )
        )

    def test_result_metadata(self):
        results = retrieve_legal_sections(
            "indemnity and guarantee",
            limit=5,
        )

        self.assertGreater(len(results), 0)

        required_fields = {
            "section_id",
            "section_number",
            "title",
            "text",
            "source",
            "jurisdiction",
            "start_page",
            "end_page",
            "lexical_rank",
            "match_type",
        }

        for result in results:
            self.assertTrue(
                required_fields.issubset(result.keys())
            )
            self.assertEqual(result["jurisdiction"], "India")
            self.assertEqual(
                result["source"],
                "Indian Contract Act, 1872",
            )

    def test_context_formatting(self):
        results = retrieve_legal_sections(
            "agreement without consideration",
            limit=3,
        )

        context = format_retrieved_context(results)

        self.assertIn("Indian Contract Act, 1872", context)
        self.assertIn("Statutory text:", context)
        self.assertIn("Section ID:", context)

    def test_empty_query_rejected(self):
        with self.assertRaises(ValueError):
            retrieve_legal_sections("   ")

    def test_invalid_limit_rejected(self):
        with self.assertRaises(ValueError):
            retrieve_legal_sections("contract", limit=0)

        with self.assertRaises(ValueError):
            retrieve_legal_sections("contract", limit=25)

    def test_unknown_jurisdiction_returns_no_results(self):
        results = retrieve_legal_sections(
            "agreement without consideration",
            jurisdiction="Unknown jurisdiction",
        )

        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
