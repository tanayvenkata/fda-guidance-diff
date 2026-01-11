"""
Embedding Model Evaluation - Chunk-Level Labels

Compare embedding models using precise chunk-level ground truth.
Each query maps to exactly one chunk_id (no fuzzy page overlap).

Metrics:
- MRR: How high does the correct chunk appear?
- Recall@K: Is the correct chunk in top K?
- NDCG: Ranking quality
"""

import os
import json
import math
from pathlib import Path
from dotenv import load_dotenv
import numpy as np
from sentence_transformers import SentenceTransformer

import sys
sys.path.insert(0, str(Path(__file__).parent))
from chunking_strategies import FDAChunker

load_dotenv()

DATA_DIR = Path("data")
EVAL_DIR = DATA_DIR / "eval"

# Models to test
EMBEDDING_MODELS = [
    "BAAI/bge-base-en-v1.5",
    "BAAI/bge-large-en-v1.5",
    "BAAI/bge-m3",
    "sentence-transformers/all-MiniLM-L6-v2",
]


def load_chunk_queries() -> list[dict]:
    """Load chunk-level query labels"""
    with open(EVAL_DIR / "chunk_queries_cleaned.json") as f:
        return json.load(f)


def compute_mrr(retrieved_ids: list[str], relevant_id: str, k: int = 10) -> float:
    """MRR: Reciprocal rank of the correct chunk"""
    for rank, chunk_id in enumerate(retrieved_ids[:k], 1):
        if chunk_id == relevant_id:
            return 1.0 / rank
    return 0.0


def compute_recall_at_k(retrieved_ids: list[str], relevant_id: str, k: int = 10) -> float:
    """Recall@K: Is the correct chunk in top K? (binary for single relevance)"""
    return 1.0 if relevant_id in retrieved_ids[:k] else 0.0


def compute_ndcg(retrieved_ids: list[str], relevant_id: str, k: int = 10) -> float:
    """NDCG: For single relevance, this simplifies to DCG of that one item"""
    for rank, chunk_id in enumerate(retrieved_ids[:k], 1):
        if chunk_id == relevant_id:
            # DCG = 1 / log2(rank + 1), ideal DCG = 1 / log2(2) = 1
            return (1.0 / math.log2(rank + 1)) / 1.0
    return 0.0


class ChunkIndex:
    """Simple dense retrieval index"""

    def __init__(self, chunks: list, model: SentenceTransformer):
        self.chunks = chunks
        self.chunk_ids = [c.chunk_id for c in chunks]
        self.model = model
        print(f"    Embedding {len(chunks)} chunks...")
        texts = [c.text for c in chunks]
        self.embeddings = model.encode(texts, show_progress_bar=False)
        # Normalize for cosine similarity
        self.embeddings = self.embeddings / np.linalg.norm(self.embeddings, axis=1, keepdims=True)

    def search(self, query: str, k: int = 10) -> list[str]:
        """Dense retrieval via cosine similarity, returns chunk_ids"""
        query_embedding = self.model.encode([query], show_progress_bar=False)[0]
        query_embedding = query_embedding / np.linalg.norm(query_embedding)

        similarities = np.dot(self.embeddings, query_embedding)
        top_indices = np.argsort(similarities)[::-1][:k]

        return [self.chunk_ids[i] for i in top_indices]


def evaluate_model(model_name: str, chunks: list, queries: list[dict], k: int = 10) -> dict:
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

    print(f"    Evaluating {len(queries)} queries...")
    for item in queries:
        query = item["question"]
        relevant_chunk_id = item["chunk_id"]

        retrieved_ids = index.search(query, k=k)

        mrrs.append(compute_mrr(retrieved_ids, relevant_chunk_id, k))
        recalls.append(compute_recall_at_k(retrieved_ids, relevant_chunk_id, k))
        ndcgs.append(compute_ndcg(retrieved_ids, relevant_chunk_id, k))

    return {
        "model": model_name,
        "mrr": np.mean(mrrs),
        "recall_at_k": np.mean(recalls),
        "ndcg": np.mean(ndcgs),
        "num_queries": len(mrrs)
    }


def main():
    print("=" * 70)
    print("Embedding Model Evaluation (Chunk-Level Labels)")
    print("=" * 70)

    # Load chunk-level queries
    print("\nLoading chunk-level queries...")
    queries = load_chunk_queries()
    print(f"  {len(queries)} queries")

    # Chunk the 2025 document (what we're searching)
    print("\nChunking with parent_child strategy...")
    chunker = FDAChunker(
        Path("data/raw/cybersecurity_2023.pdf"),
        "cybersecurity_2025",
        "2025"
    )
    chunks = chunker.chunk_parent_child()
    print(f"  {len(chunks)} chunks")

    # Evaluate each model
    print("\n" + "=" * 70)
    print("Evaluating Models")
    print("=" * 70)

    results = []
    for model_name in EMBEDDING_MODELS:
        result = evaluate_model(model_name, chunks, queries, k=10)
        if result:
            results.append(result)
            print(f"    MRR: {result['mrr']:.3f} | Recall@10: {result['recall_at_k']:.3f} | NDCG: {result['ndcg']:.3f}")

    # Summary table
    print("\n" + "=" * 70)
    print("RESULTS SUMMARY (Chunk-Level Labels)")
    print("=" * 70)
    print(f"\n{'Model':<45} {'MRR':>8} {'Recall@10':>10} {'NDCG':>8}")
    print("-" * 75)

    # Sort by MRR
    results.sort(key=lambda x: x["mrr"], reverse=True)

    for r in results:
        model_short = r["model"].split("/")[-1]
        print(f"{model_short:<45} {r['mrr']:>8.3f} {r['recall_at_k']:>10.3f} {r['ndcg']:>8.3f}")

    # Winner
    winner = results[0]
    print(f"\n{'=' * 70}")
    print(f"WINNER: {winner['model']}")
    print(f"  MRR: {winner['mrr']:.3f}")
    print(f"  Recall@10: {winner['recall_at_k']:.3f}")
    print(f"  NDCG: {winner['ndcg']:.3f}")
    print(f"{'=' * 70}")

    # Save results
    results_path = EVAL_DIR / "embedding_eval_chunklevel_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_path}")


if __name__ == "__main__":
    main()
