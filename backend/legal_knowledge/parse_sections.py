import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "extracted.txt"
SECTIONS_OUTPUT = BASE_DIR / "sections.json"
AUDIT_OUTPUT = BASE_DIR / "sections_audit.json"

FIRST_STATUTORY_PAGE = 10
MAX_SECTION_NUMBER = 238
KNOWN_REPEALED_RANGES = [(76, 123)]


PAGE_PATTERN = re.compile(
    r"^\s*---\s*PAGE\s+(\d+)\s*---\s*$",
    re.IGNORECASE,
)

START_PATTERN = re.compile(
    r"""
    ^\s*
    (?:(?:\d+)\s*\[\s*)?
    (?P<number>\d{1,4}[A-Z]?)
    \s*\.
    """,
    re.VERBOSE,
)

HEADING_END_PATTERN = re.compile(r"\.\s*[—–-]\s*")

CHAPTER_BOUNDARY_PATTERN = re.compile(
    r"(?:^|\s)\[?\s*CHAPTER\s+(?:[IVXLCDM]+|\d+)\b",
    re.IGNORECASE,
)

FOOTNOTE_START_PATTERN = re.compile(
    r"""
    ^\s*
    \d+\s*\.\s*
    (?:
        As\s+to\b |
        For\b |
        See\b |
        Ss?\.\s |
        Subs?\.\s |
        Ins?\.\s |
        Reps?\.\s |
        The\s+words\b |
        The\s+expression\b |
        Exceptions?\s+\d+\b
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

FOOTNOTE_RESUME_PATTERN = re.compile(
    r"""
    ^\s*
    (?:\d+\s*)?
    [\[(]?\s*
    (?:
        Exception\b |
        Provided\s+that\b |
        Explanation\b |
        Illustrations?\b |
        \(\d+\)\s* |
        \([a-z]\)\s*
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

INLINE_EDITORIAL_PATTERN = re.compile(
    r"""
    \b
    \d+\s*\.\s*
    (?:
        Subs?\.\s |
        Ins?\.\s |
        Reps?\.\s |
        See\s+s\.\s |
        The\s+words\b |
        The\s+expression\b
    )
    .*
    (?=IndiaCode\s+\d+|$)
    """,
    re.IGNORECASE | re.VERBOSE,
)

INDIACODE_PATTERN = re.compile(
    r"\bIndiaCode\s+\d+\b",
    re.IGNORECASE,
)

SECTION_178A_FOOTNOTE_PATTERN = re.compile(
    r"\bs\.\s*55\.\s*(?=\d+\.?\s*Ss?\.?\s*178)",
    re.IGNORECASE,
)


def normalize_space(value):
    return re.sub(r"\s+", " ", value).strip()


def is_repealed_number(number):
    if not number.isdigit():
        return False

    value = int(number)

    return any(
        start <= value <= end
        for start, end in KNOWN_REPEALED_RANGES
    )


def normalize_section_number(raw_number):
    raw_number = raw_number.strip()

    if not raw_number:
        return None

    if raw_number[-1:].isalpha():
        numeric_part = raw_number[:-1]
        suffix = raw_number[-1:].upper()
    else:
        numeric_part = raw_number
        suffix = ""

    if not numeric_part.isdigit():
        return None

    value = int(numeric_part)

    if 1 <= value <= MAX_SECTION_NUMBER:
        return f"{value}{suffix}"

    if suffix:
        return None

    for prefix_length in range(1, len(numeric_part)):
        remainder = numeric_part[prefix_length:]

        if not remainder.isdigit():
            continue

        candidate = int(remainder)

        if 1 <= candidate <= MAX_SECTION_NUMBER:
            return str(candidate)

    return None


def parse_heading(lines, start_index):
    first_line = lines[start_index].strip()

    start_match = START_PATTERN.match(first_line)

    if not start_match:
        return None

    section_number = normalize_section_number(
        start_match.group("number")
    )

    if not section_number:
        return None

    combined = first_line
    consumed = 1

    for offset in range(4):
        match = HEADING_END_PATTERN.search(combined)

        if match:
            heading_text = combined[:match.start()]
            body_start = combined[match.end():]

            start_match = START_PATTERN.match(heading_text)

            if not start_match:
                return None

            title_text = heading_text[start_match.end():]
            title = normalize_space(title_text)

            if not title or len(title) < 3:
                return None

            return {
                "section_number": section_number,
                "title": title,
                "body": body_start.strip(),
                "consumed": consumed,
            }

        next_index = start_index + offset + 1

        if next_index >= len(lines):
            break

        next_line = lines[next_index].strip()

        if not next_line:
            break

        if PAGE_PATTERN.match(next_line):
            break

        if START_PATTERN.match(next_line):
            break

        if CHAPTER_BOUNDARY_PATTERN.search(next_line):
            break

        combined += " " + next_line
        consumed += 1

    return None


def split_pages(text):
    pages = []
    current_page_number = None
    current_lines = []

    for line in text.splitlines():
        page_match = PAGE_PATTERN.match(line)

        if page_match:
            if current_page_number is not None:
                pages.append({
                    "page": current_page_number,
                    "lines": current_lines,
                })

            current_page_number = int(page_match.group(1))
            current_lines = []
            continue

        if current_page_number is not None:
            current_lines.append(line)

    if current_page_number is not None:
        pages.append({
            "page": current_page_number,
            "lines": current_lines,
        })

    return pages


def find_section_starts(pages):
    starts = []

    for page in pages:
        page_number = page["page"]

        if page_number < FIRST_STATUTORY_PAGE:
            continue

        lines = page["lines"]
        index = 0

        while index < len(lines):
            parsed = parse_heading(lines, index)

            if parsed:
                starts.append({
                    "section_number": parsed["section_number"],
                    "title": parsed["title"],
                    "body": parsed["body"],
                    "page": page_number,
                    "line_index": index,
                    "consumed": parsed["consumed"],
                    "lines": lines,
                })

                index += parsed["consumed"]
            else:
                index += 1

    return starts


def remove_footnote_blocks(lines):
    cleaned = []
    skipping_footnote = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            if not skipping_footnote:
                cleaned.append(line)
            continue

        if FOOTNOTE_START_PATTERN.match(stripped):
            skipping_footnote = True
            continue

        if skipping_footnote:
            if FOOTNOTE_RESUME_PATTERN.match(stripped):
                skipping_footnote = False
                cleaned.append(line)
            else:
                continue
        else:
            cleaned.append(line)

    return cleaned


def remove_confirmed_inline_editorial_notes(text, section_number):
    if section_number == "23":
        text = re.sub(
            r"""
            \b1\.\s*The\s+original\s+words\b
            .*?
            (?=\bIllustrations\b)
            """,
            "",
            text,
            count=1,
            flags=re.IGNORECASE | re.VERBOSE,
        )

    elif section_number == "28":
        text = re.sub(
            r"""
            \b1\.\s*Exceptions\s+2\s+and\s+3\s+
            rep\.\s+by\s+Act\s+9\s+of\s+1932
            \b.*?
            (?=\bExplanation\s*\.?\s*[-—–])
            """,
            "",
            text,
            count=1,
            flags=re.IGNORECASE | re.VERBOSE,
        )

        text = re.sub(
            r"\b3\s*\*{3,}\s*\.?",
            "",
            text,
        )

    elif section_number == "154":
        text = re.sub(
            r"""
            \b1\.\s*The\s+responsibility\s+of\s+
            the\s+Trustees\s+of\s+the\s+Port\s+of\s+Madras
            \b.*?
            (?=\bIllustrations\b)
            """,
            "",
            text,
            count=1,
            flags=re.IGNORECASE | re.VERBOSE,
        )

    return text


def clean_section_text(value, section_number):
    text = value

    if section_number == "178A":
        text = re.sub(
            r",\s*but\s+s\.\s*55\.\s*the\s+contract",
            ", but the contract",
            text,
            flags=re.IGNORECASE,
        )

        text = text.replace("]", "")

    text = remove_confirmed_inline_editorial_notes(
        text,
        section_number,
    )

    text = SECTION_178A_FOOTNOTE_PATTERN.sub("", text)
    text = INLINE_EDITORIAL_PATTERN.sub("", text)
    text = INDIACODE_PATTERN.sub("", text)

    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r"([,;:])\s*([,;:])", r"\1", text)

    return normalize_space(text)


def extract_sections(pages):
    starts = find_section_starts(pages)

    sections = []
    seen = set()

    page_lookup = {
        page["page"]: page["lines"]
        for page in pages
    }

    for position, start in enumerate(starts):
        section_number = start["section_number"]

        if section_number in seen:
            continue

        seen.add(section_number)

        content_lines = []

        if start["body"]:
            content_lines.append(start["body"])

        current_page = start["page"]
        current_lines = start["lines"]
        current_index = (
            start["line_index"] + start["consumed"]
        )

        next_start = (
            starts[position + 1]
            if position + 1 < len(starts)
            else None
        )

        section_finished = False

        while not section_finished:
            while current_index < len(current_lines):
                line = current_lines[current_index].strip()

                if next_start:
                    if (
                        current_page == next_start["page"]
                        and current_index >= next_start["line_index"]
                    ):
                        section_finished = True
                        break

                chapter_match = CHAPTER_BOUNDARY_PATTERN.search(line)

                if chapter_match:
                    prefix = line[:chapter_match.start()].strip()

                    if prefix:
                        content_lines.append(prefix)

                    section_finished = True
                    break

                if line:
                    content_lines.append(line)

                current_index += 1

            if section_finished:
                break

            if next_start and current_page == next_start["page"]:
                break

            next_page_number = current_page + 1
            next_page_lines = page_lookup.get(next_page_number)

            if next_page_lines is None:
                break

            if (
                next_start
                and next_page_number > next_start["page"]
            ):
                break

            current_page = next_page_number
            current_lines = next_page_lines
            current_index = 0

        content_lines = remove_footnote_blocks(content_lines)

        extracted_text = clean_section_text(
            " ".join(content_lines),
            section_number,
        )

        sections.append({
            "section_number": section_number,
            "section_id": f"IN_ACT_1872_SECTION_{section_number}",
            "title": start["title"],
            "start_page": start["page"],
            "end_page": current_page,
            "text": extracted_text,
        })

    sections.sort(
        key=lambda item: (
            int(re.match(r"\d+", item["section_number"]).group()),
            item["section_number"],
        )
    )

    return sections


def build_content_integrity_checks(sections):
    section_lookup = {
        item["section_number"]: item["text"]
        for item in sections
    }

    checks = {}

    section_25 = section_lookup.get("25", "")

    checks["section_25_exception_3"] = bool(
        re.search(
            r"\(3\)\s*it is a promise",
            section_25,
            re.IGNORECASE,
        )
        and "law for the limitation of suits" in section_25.lower()
    )

    section_28 = section_lookup.get("28", "")

    checks["section_28_exception_3"] = bool(
        "exception 3" in section_28.lower()
        and "financial institution" in section_28.lower()
    )

    checks["section_28_exception_2"] = bool(
        "exception 2" in section_28.lower()
        and "arbitration" in section_28.lower()
    )

    return checks


def build_audit(pages, sections):
    extracted_ids = {
        item["section_number"]
        for item in sections
    }

    expected_numeric = {
        str(number)
        for number in range(1, MAX_SECTION_NUMBER + 1)
        if not is_repealed_number(str(number))
    }

    expected_lettered = {"19A", "178A"}
    expected_ids = expected_numeric | expected_lettered

    missing_active = sorted(
        expected_ids - extracted_ids,
        key=lambda value: (
            int(re.match(r"\d+", value).group()),
            value,
        ),
    )

    repealed_ids = [
        str(number)
        for start, end in KNOWN_REPEALED_RANGES
        for number in range(start, end + 1)
    ]

    lettered_sections = sorted(
        item["section_number"]
        for item in sections
        if item["section_number"][-1:].isalpha()
    )

    content_checks = build_content_integrity_checks(sections)

    failed_content_checks = [
        name
        for name, passed in content_checks.items()
        if not passed
    ]

    inventory_passed = not missing_active
    content_passed = not failed_content_checks

    return {
        "source_file": INPUT_PATH.name,
        "pages_detected": len(pages),
        "statutory_start_page": FIRST_STATUTORY_PAGE,
        "sections_extracted": len(sections),
        "unique_section_ids": len(extracted_ids),
        "lettered_sections": lettered_sections,
        "known_repealed_ranges": [
            {"start": start, "end": end}
            for start, end in KNOWN_REPEALED_RANGES
        ],
        "known_repealed_sections_excluded_from_active_inventory": repealed_ids,
        "expected_active_sections": len(expected_ids),
        "missing_active_sections": missing_active,
        "missing_active_count": len(missing_active),
        "inventory_status": "PASS" if inventory_passed else "INCOMPLETE",
        "content_integrity_checks": content_checks,
        "failed_content_integrity_checks": failed_content_checks,
        "content_integrity_status": "PASS" if content_passed else "INCOMPLETE",
        "status": (
            "PASS"
            if inventory_passed and content_passed
            else "INCOMPLETE"
        ),
    }


def main():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Could not find extracted.txt at: {INPUT_PATH}"
        )

    print(f"Reading: {INPUT_PATH}")

    text = INPUT_PATH.read_text(encoding="utf-8")
    pages = split_pages(text)

    if not pages:
        raise ValueError(
            "No page markers found. Expected markers like --- PAGE 10 ---."
        )

    sections = extract_sections(pages)
    audit = build_audit(pages, sections)

    SECTIONS_OUTPUT.write_text(
        json.dumps(sections, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    AUDIT_OUTPUT.write_text(
        json.dumps(audit, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print()
    print("PARSER SUMMARY")
    print("---------------------------------------------")
    print(f"Pages detected:       {audit['pages_detected']}")
    print(f"Statutory start page: {audit['statutory_start_page']}")
    print(f"Sections extracted:   {audit['sections_extracted']}")
    print(f"Unique section IDs:   {audit['unique_section_ids']}")
    print(f"Lettered sections:    {audit['lettered_sections']}")
    print(f"Expected active IDs:  {audit['expected_active_sections']}")
    print(f"Missing active IDs:   {audit['missing_active_count']}")
    print(f"Inventory status:     {audit['inventory_status']}")
    print(f"Content status:       {audit['content_integrity_status']}")
    print(f"Audit status:         {audit['status']}")

    print()
    print("CONTENT INTEGRITY CHECKS")
    print("---------------------------------------------")

    for name, passed in audit["content_integrity_checks"].items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    print()
    print("CHECKED SECTION IDS")
    print("---------------------------------------------")

    checked_ids = [
        "3", "4", "16", "19A", "25", "34", "35",
        "46", "49", "51", "65", "132", "135",
        "151", "178", "178A", "234",
    ]

    extracted_ids = {
        item["section_number"]
        for item in sections
    }

    for section_id in checked_ids:
        status = (
            "FOUND"
            if section_id in extracted_ids
            else "MISSING"
        )

        print(f"{section_id}: {status}")

    print()
    print("MISSING ACTIVE SECTIONS")
    print("---------------------------------------------")

    if audit["missing_active_sections"]:
        print(", ".join(audit["missing_active_sections"]))
    else:
        print("None")

    if audit["failed_content_integrity_checks"]:
        print()
        print("FAILED CONTENT CHECKS")
        print("---------------------------------------------")
        print(", ".join(audit["failed_content_integrity_checks"]))

    print()
    print("OUTPUT FILES")
    print("---------------------------------------------")
    print(f"Sections: {SECTIONS_OUTPUT}")
    print(f"Audit:    {AUDIT_OUTPUT}")


if __name__ == "__main__":
    main()