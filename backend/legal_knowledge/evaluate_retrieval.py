"""Small transparent retrieval smoke-evaluation set for the current statute corpus."""

from hybrid_retrieval import retrieve_hybrid_sections

CASES = [
    ("agreement without consideration", {"25"}),
    ("restraint of legal proceedings", {"28"}),
    ("indemnity and guarantee", {"124", "125", "126"}),
    ("duties of bailee and care of goods", {"151", "152", "154"}),
    ("termination and consequences of breach", {"39", "55", "73", "75"}),
]


def reciprocal_rank(results, relevant):
    for rank, item in enumerate(results, start=1):
        if item["section_number"] in relevant:
            return 1.0 / rank
    return 0.0


def main():
    total_recall = 0.0
    total_mrr = 0.0
    for query, relevant in CASES:
        results = retrieve_hybrid_sections(query, limit=10, candidate_limit=20)
        returned = {item["section_number"] for item in results}
        recall = len(returned & relevant) / len(relevant)
        mrr = reciprocal_rank(results, relevant)
        total_recall += recall
        total_mrr += mrr
        print(f"\nQuery: {query}")
        print(f"Relevant sections: {', '.join(sorted(relevant))}")
        print(f"Recall@10: {recall:.3f} | Reciprocal rank: {mrr:.3f}")
        print("Retrieved:", ", ".join(item["section_number"] for item in results))
    count = len(CASES)
    print(f"\nMacro Recall@10: {total_recall / count:.3f}")
    print(f"MRR@10: {total_mrr / count:.3f}")
    print("Note: expected sets are a compact smoke-test, not a legally exhaustive gold standard.")


if __name__ == "__main__":
    main()
