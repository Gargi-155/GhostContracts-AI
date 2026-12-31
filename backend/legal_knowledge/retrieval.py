
import re
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "legal_knowledge.db"

DEFAULT_LIMIT = 5
MAX_LIMIT = 20

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+")
SECTION_REFERENCE_PATTERN = re.compile(
    r"\bsection\s+(\d+[A-Za-z]?)\b|\bs\.\s*(\d+[A-Za-z]?)\b",
    re.IGNORECASE,
)


class LegalRetrievalError(Exception):
    pass


def tokenize_query(query: str) -> list[str]:
    return TOKEN_PATTERN.findall(query)


def extract_section_reference(query: str) -> str | None:
    match = SECTION_REFERENCE_PATTERN.search(query)

    if not match:
        return None

    return next(
        group for group in match.groups() if group is not None
    )


def build_fts_query(tokens: list[str]) -> str:
    unique_tokens = []
    seen = set()

    for token in tokens:
        normalized = token.casefold()

        if normalized not in seen:
            seen.add(normalized)
            unique_tokens.append(token)

    return " OR ".join(
        f'"{token}"' for token in unique_tokens
    )


def retrieve_legal_sections(
    query: str,
    limit: int = DEFAULT_LIMIT,
    jurisdiction: str = "India",
) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Retrieval query cannot be empty.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if limit < 1 or limit > MAX_LIMIT:
        raise ValueError(
            f"Limit must be between 1 and {MAX_LIMIT}."
        )

    if not DATABASE_PATH.exists():
        raise LegalRetrievalError(
            f"Legal knowledge database not found: {DATABASE_PATH}"
        )

    tokens = tokenize_query(query)

    if not tokens:
        raise ValueError(
            "Query must contain at least one searchable word or number."
        )

    fts_query = build_fts_query(tokens)
    exact_section = extract_section_reference(query)

    try:
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.row_factory = sqlite3.Row

            results = connection.execute(
                """
                SELECT
                    s.section_id,
                    s.section_number,
                    s.title,
                    s.text,
                    s.start_page,
                    s.end_page,
                    s.source_name,
                    s.jurisdiction,
                    bm25(sections_fts, 0.0, 0.0, 5.0, 1.0) AS lexical_rank
                FROM sections_fts
                JOIN sections AS s
                    ON s.section_id = sections_fts.section_id
                WHERE sections_fts MATCH ?
                  AND s.jurisdiction = ?
                ORDER BY lexical_rank ASC
                LIMIT ?
                """,
                (fts_query, jurisdiction, limit * 3),
            ).fetchall()

            formatted = []

            for row in results:
                formatted.append({
                    "section_id": row["section_id"],
                    "section_number": row["section_number"],
                    "title": row["title"],
                    "text": row["text"],
                    "source": row["source_name"],
                    "jurisdiction": row["jurisdiction"],
                    "start_page": row["start_page"],
                    "end_page": row["end_page"],
                    "lexical_rank": float(row["lexical_rank"]),
                    "match_type": "lexical",
                })

            if exact_section:
                exact_results = connection.execute(
                    """
                    SELECT
                        section_id,
                        section_number,
                        title,
                        text,
                        start_page,
                        end_page,
                        source_name,
                        jurisdiction
                    FROM sections
                    WHERE section_number = ?
                      AND jurisdiction = ?
                    LIMIT 1
                    """,
                    (exact_section, jurisdiction),
                ).fetchall()

                for row in exact_results:
                    exact_record = {
                        "section_id": row["section_id"],
                        "section_number": row["section_number"],
                        "title": row["title"],
                        "text": row["text"],
                        "source": row["source_name"],
                        "jurisdiction": row["jurisdiction"],
                        "start_page": row["start_page"],
                        "end_page": row["end_page"],
                        "lexical_rank": -1000.0,
                        "match_type": "exact_section_reference",
                    }

                    formatted = [
                        item for item in formatted
                        if item["section_id"] != row["section_id"]
                    ]

                    formatted.insert(0, exact_record)

            return formatted[:limit]

    except sqlite3.OperationalError as exc:
        raise LegalRetrievalError(
            f"Legal retrieval query failed: {exc}"
        ) from exc


def format_retrieved_context(results: list[dict]) -> str:
    if not results:
        return (
            "No relevant statutory provisions were retrieved. "
            "Do not infer or fabricate legal authority."
        )

    context_blocks = []

    for result in results:
        page_range = (
            str(result["start_page"])
            if result["start_page"] == result["end_page"]
            else (
                f'{result["start_page"]}-'
                f'{result["end_page"]}'
            )
        )

        context_blocks.append(
            "\n".join([
                (
                    f'{result["source"]} — '
                    f'Section {result["section_number"]}: '
                    f'{result["title"]}'
                ),
                f'Jurisdiction: {result["jurisdiction"]}',
                f'Source pages: {page_range}',
                f'Section ID: {result["section_id"]}',
                f'Statutory text:\n{result["text"]}',
            ])
        )

    return "\n\n---\n\n".join(context_blocks)


if __name__ == "__main__":
    print("GHOST CONTRACTS — LEGAL RETRIEVAL")
    print("-" * 48)

    while True:
        try:
            query = input("\nEnter a legal query (or 'exit'): ").strip()

            if query.casefold() == "exit":
                break

            results = retrieve_legal_sections(query)

            print(f"\nRetrieved {len(results)} sections.")

            for index, result in enumerate(results, start=1):
                print(
                    f"\n{index}. Section {result['section_number']}: "
                    f"{result['title']}"
                )
                print(f"   Match: {result['match_type']}")
                print(
                    f"   Pages: {result['start_page']}-"
                    f"{result['end_page']}"
                )
                print(f"   Source: {result['source']}")
                print(f"   Text: {result['text'][:500]}...")

        except (ValueError, LegalRetrievalError) as exc:
            print(f"\nRetrieval error: {exc}")
