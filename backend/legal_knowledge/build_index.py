
import json
import sqlite3
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SECTIONS_PATH = BASE_DIR / "sections.json"
DATABASE_PATH = BASE_DIR / "legal_knowledge.db"

EXPECTED_SECTION_COUNT = 192
SOURCE_NAME = "Indian Contract Act, 1872"
JURISDICTION = "India"


def load_sections():
    if not SECTIONS_PATH.exists():
        raise FileNotFoundError(
            f"Sections file not found: {SECTIONS_PATH}"
        )

    with SECTIONS_PATH.open("r", encoding="utf-8") as file:
        sections = json.load(file)

    if not isinstance(sections, list):
        raise ValueError("sections.json must contain a JSON array.")

    if len(sections) != EXPECTED_SECTION_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_SECTION_COUNT} sections, "
            f"but found {len(sections)}."
        )

    required_fields = {
        "section_number",
        "section_id",
        "title",
        "start_page",
        "end_page",
        "text",
    }

    seen_ids = set()

    for position, section in enumerate(sections, start=1):
        if not isinstance(section, dict):
            raise ValueError(
                f"Record {position} is not a JSON object."
            )

        missing = required_fields - section.keys()

        if missing:
            raise ValueError(
                f"Record {position} is missing fields: "
                f"{sorted(missing)}"
            )

        section_id = str(section["section_id"]).strip()
        section_number = str(section["section_number"]).strip()
        title = str(section["title"]).strip()
        text = str(section["text"]).strip()

        if not section_id or not section_number or not title or not text:
            raise ValueError(
                f"Record {position} contains an empty required value."
            )

        if section_id in seen_ids:
            raise ValueError(
                f"Duplicate section ID found: {section_id}"
            )

        seen_ids.add(section_id)

        if not isinstance(section["start_page"], int):
            raise ValueError(
                f"Invalid start_page for section {section_number}."
            )

        if not isinstance(section["end_page"], int):
            raise ValueError(
                f"Invalid end_page for section {section_number}."
            )

        if section["start_page"] > section["end_page"]:
            raise ValueError(
                f"Invalid page range for section {section_number}."
            )

    return sections


def create_database(sections):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sections (
                section_id TEXT PRIMARY KEY,
                section_number TEXT NOT NULL,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                start_page INTEGER NOT NULL,
                end_page INTEGER NOT NULL,
                source_name TEXT NOT NULL,
                jurisdiction TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS sections_fts
            USING fts5(
                section_id UNINDEXED,
                section_number UNINDEXED,
                title,
                text,
                tokenize='unicode61 remove_diacritics 2'
            )
        """)

        connection.execute("DELETE FROM sections")
        connection.execute("DELETE FROM sections_fts")

        section_records = []
        fts_records = []

        for section in sections:
            section_id = str(section["section_id"]).strip()
            section_number = str(section["section_number"]).strip()
            title = str(section["title"]).strip()
            text = str(section["text"]).strip()

            start_page = section["start_page"]
            end_page = section["end_page"]

            section_records.append((
                section_id,
                section_number,
                title,
                text,
                start_page,
                end_page,
                SOURCE_NAME,
                JURISDICTION,
            ))

            fts_records.append((
                section_id,
                section_number,
                title,
                text,
            ))

        with connection:
            connection.executemany("""
                INSERT INTO sections (
                    section_id,
                    section_number,
                    title,
                    text,
                    start_page,
                    end_page,
                    source_name,
                    jurisdiction
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, section_records)

            connection.executemany("""
                INSERT INTO sections_fts (
                    section_id,
                    section_number,
                    title,
                    text
                )
                VALUES (?, ?, ?, ?)
            """, fts_records)

        section_count = connection.execute(
            "SELECT COUNT(*) FROM sections"
        ).fetchone()[0]

        indexed_count = connection.execute(
            "SELECT COUNT(*) FROM sections_fts"
        ).fetchone()[0]

        if section_count != EXPECTED_SECTION_COUNT:
            raise RuntimeError(
                f"Database contains {section_count} sections."
            )

        if indexed_count != EXPECTED_SECTION_COUNT:
            raise RuntimeError(
                f"FTS index contains {indexed_count} sections."
            )

        return section_count, indexed_count

    finally:
        connection.close()


def main():
    print("GHOST CONTRACTS — LEGAL KNOWLEDGE INDEX BUILDER")
    print("-" * 52)
    print(f"Source:   {SECTIONS_PATH}")
    print(f"Database: {DATABASE_PATH}")
    print()

    try:
        sections = load_sections()
        print(f"Validated source records: {len(sections)}")

        section_count, indexed_count = create_database(sections)

        print()
        print("INDEX BUILD SUCCESSFUL")
        print("-" * 52)
        print(f"Database records: {section_count}")
        print(f"FTS5 indexed records: {indexed_count}")
        print(f"Database file: {DATABASE_PATH}")
        print("Status: PASS")

    except (OSError, ValueError, sqlite3.Error, RuntimeError) as exc:
        print()
        print("INDEX BUILD FAILED")
        print(f"Reason: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
