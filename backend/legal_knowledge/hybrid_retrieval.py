"""Hybrid lexical and semantic retrieval using Reciprocal Rank Fusion."""

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
BASE_DIR = Path(__file__).resolve().parent
VECTORS_PATH = BASE_DIR / "dense_vectors.npy"
METADATA_PATH = BASE_DIR / "dense_metadata.json"
MODEL_NAME = os.getenv("LEGAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
RRF_K = 60


@lru_cache(maxsize=1)
def _load_dense_index():
    if not VECTORS_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError(
            "Dense index is missing. Run `python build_dense_index.py` from backend/legal_knowledge first."
        )
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    if metadata.get("model_name") != MODEL_NAME:
        raise ValueError(
            f"Dense index uses {metadata.get('model_name')}; configured model is {MODEL_NAME}. Rebuild the index."
        )
    vectors = np.load(VECTORS_PATH, mmap_mode="r")
    records = metadata.get("sections", [])
    if vectors.ndim != 2 or vectors.shape[0] != len(records):
        raise ValueError("Dense vector and metadata counts do not match")
    return vectors, records


@lru_cache(maxsize=1)
def _load_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME, device="cpu")


def reciprocal_rank_fusion(rankings: list[list[dict]], limit: int = 5, k: int = RRF_K) -> list[dict]:
    if limit < 1:
        raise ValueError("limit must be at least 1")
    fused = {}
    for ranking_name, ranking in enumerate(rankings):
        for rank, item in enumerate(ranking, start=1):
            key = item["section_id"]
            if key not in fused:
                fused[key] = {**item, "rrf_score": 0.0, "lexical_rank": None, "semantic_rank": None}
            fused[key]["rrf_score"] += 1.0 / (k + rank)
            if ranking_name == 0:
                fused[key]["lexical_rank"] = rank
            elif ranking_name == 1:
                fused[key]["semantic_rank"] = rank
    return sorted(fused.values(), key=lambda item: item["rrf_score"], reverse=True)[:limit]


def retrieve_semantic_sections(query: str, limit: int = 10, jurisdiction: str = "India") -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if limit < 1:
        raise ValueError("limit must be at least 1")

    vectors, records = _load_dense_index()
    model = _load_model()
    query_vector = model.encode([query.strip()], convert_to_numpy=True, normalize_embeddings=True)[0]
    scores = np.asarray(vectors @ query_vector, dtype=np.float32)
    order = np.argsort(-scores)

    results = []
    for index in order:
        record = records[int(index)]
        if record.get("jurisdiction") != jurisdiction:
            continue
        results.append({**record, "semantic_score": float(scores[index]), "match_type": "semantic"})
        if len(results) == limit:
            break
    return results


def retrieve_hybrid_sections(
    query: str,
    limit: int = 5,
    jurisdiction: str = "India",
    candidate_limit: int = 20,
) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if candidate_limit < limit or candidate_limit > 20:
        raise ValueError("candidate_limit must be between limit and 20 because lexical retrieval supports at most 20 candidates")

    try:
        from .retrieval import retrieve_legal_sections
    except ImportError:
        from retrieval import retrieve_legal_sections
    lexical = retrieve_legal_sections(query, limit=candidate_limit, jurisdiction=jurisdiction)
    semantic = retrieve_semantic_sections(query, limit=candidate_limit, jurisdiction=jurisdiction)
    fused = reciprocal_rank_fusion([lexical, semantic], limit=limit)
    for item in fused:
        item["match_type"] = "hybrid"
    return fused


if __name__ == "__main__":
    print("India legal hybrid retrieval")
    while True:
        query = input("\nQuery (or 'exit'): ").strip()
        if query.lower() in {"exit", "quit"}:
            break
        if not query:
            continue
        try:
            for rank, item in enumerate(retrieve_hybrid_sections(query, limit=5), start=1):
                print(f"{rank}. Section {item['section_number']} — {item['title']} | RRF {item['rrf_score']:.5f}")
        except Exception as exc:
            print(f"Retrieval error: {exc}")
