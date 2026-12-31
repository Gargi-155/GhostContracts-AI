"""Retrieve relevant Indian Contract Act sections for contract analysis."""

import re
from functools import lru_cache

try:
    from .hybrid_retrieval import retrieve_hybrid_sections
except ImportError:
    from hybrid_retrieval import retrieve_hybrid_sections


TOPIC_QUERIES = (
    (r"\b(terminat\w*|breach|default|repudiat\w*|rescission|cancel\w*)\b",
     "termination breach consequences damages of contract"),
    (r"\b(damag\w*|compensation|loss|losses|penalt\w*|liquidated)\b",
     "compensation damages loss caused by breach of contract"),
    (r"\b(indemnit\w*|hold harmless)\b",
     "indemnity contract of indemnity rights liabilities"),
    (r"\b(guarant\w*|surety|principal debtor)\b",
     "contract of guarantee surety liability"),
    (r"\b(consideration|without consideration|gift|gratuitous)\b",
     "agreement without consideration valid exceptions"),
    (r"\b(restraint|non.?compete|non.?solicit|exclusive|exclusivity)\b",
     "agreement in restraint of trade legal proceedings"),
    (r"\b(bailment|bailee|bailor|custody|goods entrusted)\b",
     "duties of bailee care of goods bailment"),
    (r"\b(agent|agency|principal|commission)\b",
     "agency authority of agent duties principal"),
    (r"\b(fraud|misrepresent\w*|coercion|undue influence|mistake)\b",
     "free consent fraud misrepresentation coercion undue influence mistake"),
    (r"\b(performance|perform|fulfil\w*|fulfill\w*|obligation)\b",
     "performance of contract obligations"),
    (r"\b(void|voidable|unlawful|illegal|public policy)\b",
     "void agreements unlawful consideration object public policy"),
)


def build_retrieval_queries(contract_text: str) -> list[str]:
    text = contract_text.casefold()
    queries = [
        query
        for pattern, query in TOPIC_QUERIES
        if re.search(pattern, text)
    ]
    return queries[:8]


@lru_cache(maxsize=128)
def _retrieve_cached(query: str, jurisdiction: str, limit: int):
    return retrieve_hybrid_sections(
        query,
        limit=limit,
        jurisdiction=jurisdiction,
        candidate_limit=20,
    )


def retrieve_legal_context(
    contract_text: str,
    jurisdiction: str = "India",
    per_query_limit: int = 3,
    total_limit: int = 12,
) -> list[dict]:
    if not isinstance(contract_text, str) or not contract_text.strip():
        return []
    if jurisdiction.strip().casefold() != "india":
        return []

    queries = build_retrieval_queries(contract_text)
    if not queries:
        return []

    by_section = {}
    for query in queries:
        for item in _retrieve_cached(query, "India", per_query_limit):
            section_id = item.get("section_id")
            if not section_id:
                continue
            current = by_section.get(section_id)
            if current is None or item.get("rrf_score", 0) > current.get("rrf_score", 0):
                by_section[section_id] = {
                    **item,
                    "retrieval_query": query,
                }

    ranked = sorted(
        by_section.values(),
        key=lambda item: item.get("rrf_score", 0),
        reverse=True,
    )
    return ranked[:total_limit]


def format_legal_context(sources: list[dict]) -> str:
    if not sources:
        return "No relevant statutory excerpts were retrieved."

    blocks = []
    for item in sources:
        section = item.get("section_number", "")
        title = item.get("title", "")
        source = item.get("source", "Indian Contract Act, 1872")
        text = item.get("text", "")
        pages = ""
        start_page = item.get("start_page")
        end_page = item.get("end_page")
        if start_page is not None:
            pages = f"; source pages {start_page}"
            if end_page is not None and end_page != start_page:
                pages += f"-{end_page}"

        blocks.append(
            f"Source: {source}, Section {section} — {title}{pages}\n"
            f"Source ID: {item.get('section_id', '')}\n"
            f"Retrieved excerpt:\n{text}"
        )
    return "\n\n---\n\n".join(blocks)
