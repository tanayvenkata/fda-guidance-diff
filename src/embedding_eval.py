"""
Embedding Model Evaluation

Compare embedding models while holding chunking (parent_child) constant.

Metrics:
- MRR: How high does the first relevant result appear?
- Recall@K: What fraction of relevant chunks appear in top K?
- NDCG: Are relevant results ranked higher than irrelevant ones?
"""

import os
import json
import math
from pathlib import Path
from dotenv import load_dotenv
import numpy as np
from sentence_transformers import SentenceTransformer

from chunking_strategies import chunk_all_strategies, Chunk

load_dotenv()

DATA_DIR = Path("data")
EVAL_DIR = DATA_DIR / "eval"

# Models to test
EMBEDDING_MODELS = [
    "BAAI/bge-base-en-v1.5",      # Current baseline
    "BAAI/bge-large-en-v1.5",     # Larger BGE
    "BAAI/bge-m3",                 # Latest BGE, strong retrieval
    "sentence-transformers/all-MiniLM-L6-v2",  # Lightweight alternative
]


def load_test_set() -> list[dict]:
    """Load query-region pairs"""
    with open(EVAL_DIR / "query_region_pairs.json") as f:
        return json.load(f)


def load_regions() -> dict[str, dict]:
    """Load region definitions"""
    regions = {}
    for f in (DATA_DIR / "regions").glob("*.json"):
        with open(f) as file:
            data = json.load(file)
            for r in data:
                regions[r["region_id"]] = r
    return regions


def chunk_overlaps_region(chunk: Chunk, region: dict) -> bool:
    """Check if a chunk overlaps with a region"""
    if chunk.doc_id != region["doc_id"]:
        return False
    chunk_pages = set(chunk.pages)
    region_pages = set(region["pages"])
    return bool(chunk_pages & region_pages)


def compute_mrr(retrieved_chunks: list[Chunk], relevant_regions: list[dict], k: int = 10) -> float:
    """MRR: Reciprocal rank of first relevant result"""
    top_k = retrieved_chunks[:k]
    for rank, chunk in enumerate(top_k, 1):
        for region in relevant_regions:
            if chunk_overlaps_region(chunk, region):
                return 1.0 / rank
    return 0.0


def compute_recall_at_k(retrieved_chunks: list[Chunk], relevant_regions: list[dict], k: int = 10) -> float:
    """Recall@K: What fraction of relevant regions are covered by top-k chunks?"""
    top_k = retrieved_chunks[:k]

    # Count how many relevant regions have at least one overlapping chunk
    regions_found = 0
    for region in relevant_regions:
        for chunk in top_k:
            if chunk_overlaps_region(chunk, region):
                regions_found += 1
                break

    return regions_found / len(relevant_regions) if relevant_regions else 0.0


def compute_dcg(relevances: list[int], k: int) -> float:
    """Compute Discounted Cumulative Gain"""
    dcg = 0.0
    for i, rel in enumerate(relevances[:k], 1):
        dcg += rel / math.log2(i + 1)
    return dcg


def compute_ndcg(retrieved_chunks: list[Chunk], relevant_regions: list[dict], k: int = 10) -> float:
    """NDCG: Normalized Discounted Cumulative Gain"""
    top_k = retrieved_chunks[:k]

    # Build relevance scores
    relevances = []
    for chunk in top_k:
        is_relevant = any(chunk_overlaps_region(chunk, r) for r in relevant_regions)
        relevances.append(1 if is_relevant else 0)

    dcg = compute_dcg(relevances, k)

    # Ideal DCG
    num_relevant_found = sum(relevances)
    ideal_relevances = [1] * num_relevant_found + [0] * (k - num_relevant_found)
    idcg = compute_dcg(ideal_relevances, k)

    if idcg == 0:
        return 0.0

    return min(dcg / idcg, 1.0)


class ChunkIndex:
    """Simple dense retrieval index"""

    def __init__(self, chunks: list[Chunk], model: SentenceTransformer):
        self.chunks = chunks
        self.model = model
        print(f"    Embedding {len(chunks)} chunks...")
        texts = [c.text for c in chunks]
        self.embeddings = model.encode(texts, show_progress_bar=False)

    def search(self, query: str, k: int = 10) -> list[Chunk]:
        """Dense retrieval via cosine similarity"""
        query_embedding = self.model.encode([query], show_progress_bar=False)[0]

        # Cosine similarity
        similarities = np.dot(self.embeddings, query_embedding) / (
            np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_embedding)
        )

        top_indices = np.argsort(similarities)[-k:][::-1]
        return [self.chunks[i] for i in top_indices]


def evaluate_model(
    model_name: str,
    chunks: list[Chunk],
    test_set: list[dict],
    regions: dict[str, dict],
    k: int = 10
) -> dict:
    """Evaluate a single embedding model"""

    print(f"\n  Loading model: {model_name}")
    try:
        model = SentenceTransformer(model_name)
    except Exception as e:
        print(f"    ERROR: Failed to load model: {e}")
        return None

    # Build index
    index = ChunkIndex(chunks, model)

    # Evaluate each query
    mrrs = []
    recalls = []
    ndcgs = []

    print(f"    Evaluating {len(test_set)} queries...")
    for item in test_set:
        query = item["query"]
        relevant_region_ids = [r["region_id"] for r in item["relevant_regions"]]
        relevant_regions = [regions[rid] for rid in relevant_region_ids if rid in regions]

        if not relevant_regions:
            continue

        retrieved = index.search(query, k=k)

        mrrs.append(compute_mrr(retrieved, relevant_regions, k))
        recalls.append(compute_recall_at_k(retrieved, relevant_regions, k))
        ndcgs.append(compute_ndcg(retrieved, relevant_regions, k))

    return {
        "model": model_name,
        "mrr": np.mean(mrrs),
        "recall_at_k": np.mean(recalls),
        "ndcg": np.mean(ndcgs),
        "num_queries": len(mrrs)
    }


def main():
    print("="*70)
    print("Embedding Model Evaluation")
    print("="*70)

    # Load test set and regions
    print("\nLoading test set...")
    test_set = load_test_set()
    regions = load_regions()
    print(f"  {len(test_set)} queries, {len(regions)} regions")

    # Chunk with parent_child (locked in strategy)
    print("\nChunking with parent_child strategy...")
    docs = [
        (Path("data/raw/cybersecurity_2014.pdf"), "cybersecurity_2014", "2014"),
        (Path("data/raw/cybersecurity_2023.pdf"), "cybersecurity_2025", "2025"),
    ]

    all_chunks = []
    for pdf_path, doc_id, version in docs:
        strategies = chunk_all_strategies(pdf_path, doc_id, version)
        all_chunks.extend(strategies["parent_child"])

    print(f"  {len(all_chunks)} chunks total")

    # Evaluate each model
    print("\n" + "="*70)
    print("Evaluating Models")
    print("="*70)

    results = []
    for model_name in EMBEDDING_MODELS:
        result = evaluate_model(model_name, all_chunks, test_set, regions, k=10)
        if result:
            results.append(result)
            print(f"    MRR: {result['mrr']:.3f} | Recall@10: {result['recall_at_k']:.3f} | NDCG: {result['ndcg']:.3f}")

    # Summary table
    print("\n" + "="*70)
    print("RESULTS SUMMARY")
    print("="*70)
    print(f"\n{'Model':<45} {'MRR':>8} {'Recall@10':>10} {'NDCG':>8}")
    print("-"*70)

    # Sort by MRR
    results.sort(key=lambda x: x["mrr"], reverse=True)

    for r in results:
        model_short = r["model"].split("/")[-1]
        print(f"{model_short:<45} {r['mrr']:>8.3f} {r['recall_at_k']:>10.3f} {r['ndcg']:>8.3f}")

    # Winner
    winner = results[0]
    print(f"\n{'='*70}")
    print(f"WINNER: {winner['model']}")
    print(f"  MRR: {winner['mrr']:.3f}")
    print(f"  Recall@10: {winner['recall_at_k']:.3f}")
    print(f"  NDCG: {winner['ndcg']:.3f}")
    print(f"{'='*70}")

    # Save results
    results_path = EVAL_DIR / "embedding_eval_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_path}")


if __name__ == "__main__":
    main()
