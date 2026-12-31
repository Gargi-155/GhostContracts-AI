
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import fitz

BASE_DIR = Path(__file__).resolve().parent
DOCUMENTS_DIR = BASE_DIR / "documents"

SOURCES = [
    {
        "source_id": "IN_ACT_1872_09",
        "title": "The Indian Contract Act, 1872",
        "act_number": "9 of 1872",
        "year": 1872,
        "issuing_body": "Parliament of India",
        "jurisdiction": "India",
        "source_authority": "India Code",
        "source_url": (
            "https://indiacode.gov.in/server/api/core/bitstreams/"
            "e7571d39-11a7-4a2c-86e3-c515ae43e617/content"
        ),
        "verification_status": "pending",
        "commencement_status": "verify",
    }
]

MAX_DOWNLOAD_SIZE = 25 * 1024 * 1024


def download_pdf(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "GhostContracts/1.0 LegalKnowledgeIngestion"
        },
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        content_type = response.headers.get("Content-Type", "").lower()
        content = response.read(MAX_DOWNLOAD_SIZE + 1)

    if len(content) > MAX_DOWNLOAD_SIZE:
        raise ValueError("Downloaded document exceeds the 25 MB limit.")

    if not content.startswith(b"%PDF-"):
        raise ValueError(
            f"Source did not return a valid PDF. Content-Type: {content_type}"
        )

    return content


def extract_pdf_text(pdf_content: bytes) -> tuple[str, int]:
    pages = []

    with fitz.open(stream=pdf_content, filetype="pdf") as document:
        page_count = len(document)

        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text("text").strip()

            pages.append(
                f"\n--- PAGE {page_number} ---\n{page_text}"
            )

    return "\n".join(pages), page_count


def ingest_source(source: dict) -> dict:
    source_id = source["source_id"]
    output_dir = DOCUMENTS_DIR / source_id
    output_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = output_dir / "original.pdf"
    text_path = output_dir / "extracted.txt"
    metadata_path = output_dir / "metadata.json"

    if pdf_path.exists() or text_path.exists() or metadata_path.exists():
        raise FileExistsError(
            f"Existing ingestion found for {source_id}. "
            "Move or archive it before running ingestion again."
        )

    print(f"Downloading: {source['title']}")

    pdf_content = download_pdf(source["source_url"])

    checksum = hashlib.sha256(pdf_content).hexdigest()

    extracted_text, page_count = extract_pdf_text(pdf_content)

    if not extracted_text.strip():
        raise ValueError("No extractable text found in the PDF.")

    downloaded_at = datetime.now(timezone.utc).isoformat()

    metadata = {
        **source,
        "downloaded_at": downloaded_at,
        "sha256": checksum,
        "file_name": "original.pdf",
        "text_file": "extracted.txt",
        "page_count": page_count,
        "character_count": len(extracted_text),
        "verification_status": "pending",
        "commencement_status": "verify",
    }

    pdf_path.write_bytes(pdf_content)
    text_path.write_text(extracted_text, encoding="utf-8")
    metadata_path.write_text(
        json.dumps(metadata, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "source_id": source_id,
        "title": source["title"],
        "page_count": page_count,
        "character_count": len(extracted_text),
        "sha256": checksum,
        "output_directory": str(output_dir),
        "status": "success",
    }


def main():
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    for source in SOURCES:
        try:
            result = ingest_source(source)
            print(json.dumps(result, indent=4))

        except Exception as exc:
            print(
                json.dumps(
                    {
                        "source_id": source["source_id"],
                        "status": "failed",
                        "error": str(exc),
                    },
                    indent=4,
                )
            )


if __name__ == "__main__":
    main()
