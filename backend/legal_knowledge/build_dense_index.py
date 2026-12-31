"""Build a normalized semantic vector index from the curated legal sections."""

import json
import os
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
SECTIONS_PATH = BASE_DIR / "sections.json"
VECTORS_PATH = BASE_DIR / "dense_vectors.npy"
METADATA_PATH = BASE_DIR / "dense_metadata.json"
MODEL_NAME = os.getenv("LEGAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


def main() -> None:
    if not SECTIONS_PATH.exists():
        raise FileNotFoundError(f"Missing source file: {SECTIONS_PATH}")

    sections = json.loads(SECTIONS_PATH.read_text(encoding="utf-8"))
    if not isinstance(sections, list) or not sections:
        raise ValueError("sections.json must contain a non-empty JSON array")

    seen = set()
    documents = []
    metadata = []
    for item in sections:
        required = ("section_id", "section_number", "title", "text")
        if not isinstance(item, dict) or any(not item.get(key) for key in required):
            raise ValueError("Every section must contain section_id, section_number, title and text")
        section_id = item["section_id"]
        if section_id in seen:
            raise ValueError(f"Duplicate section_id: {section_id}")
        seen.add(section_id)
        documents.append(f"Section {item['section_number']}: {item['title']}\n{item['text']}")
        metadata.append({
            "section_id": section_id,
            "section_number": str(item["section_number"]),
            "title": item["title"],
            "text": item["text"],
            "source": "Indian Contract Act, 1872",
            "jurisdiction": "India",
            "start_page": item.get("start_page"),
            "end_page": item.get("end_page"),
        })

    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    vectors = model.encode(
        documents,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    ).astype(np.float32)

    if vectors.ndim != 2 or vectors.shape[0] != len(metadata):
        raise RuntimeError("Embedding output does not match the section inventory")

    np.save(VECTORS_PATH, vectors)
    METADATA_PATH.write_text(json.dumps({
        "model_name": MODEL_NAME,
        "vector_count": len(metadata),
        "dimension": int(vectors.shape[1]),
        "sections": metadata,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Sections embedded: {len(metadata)}")
    print(f"Vector dimensions: {vectors.shape[1]}")
    print(f"Vectors: {VECTORS_PATH}")
    print(f"Metadata: {METADATA_PATH}")
    print("Status: PASS")


if __name__ == "__main__":
    main()
