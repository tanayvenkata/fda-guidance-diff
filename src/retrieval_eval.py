"""
Retrieval Strategy Evaluation

Compare dense vs sparse (BM25) vs hybrid (RRF) retrieval.
Uses same query-region pairs as embedding eval for ground truth.
"""

import os
import json
import math
from pathlib import Path
from collections import defaultdict
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

# BM25 implementation
from rank_bm25 import BM25Okapi
import re

import sys
sys.path.insert(0, str(Path(__file__).parent))
from chunking_strategies import FDAChunker

load_dotenv()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5")


def tokenize(text: str) -> list[str]:
    """Simple tokenizer for BM25"""
    # Lowercase, split on non-alphanumeric, remove short tokens
    tokens = re.findall(r'\b[a-z0-9]+\b', text.lower())
    return [t for t in tokens if len(t) > 2]


class RetrievalIndex:
    """Index supporting dense, sparse, and hybrid retrieval"""

    def __init__(self, chunks: list, embedding_model: SentenceTransformer):
        self.chunks = chunks
        self.chunk_ids = [c.chunk_id for c in chunks]
        self.texts = [c.text for c in chunks]

        # Dense: embed all chunks
        print("  Creating dense index (embeddings)...")
        self.embeddings = embedding_model.encode(self.texts, show_progress_bar=False)
        self.embeddings = np.array(self.embeddings)
        # Normalize for cosine similarity
        self.embeddings_norm = self.embeddings / np.linalg.norm(self.embeddings, axis=1, keepdims=True)

        # Sparse: BM25 index
        print("  Creating sparse index (BM25)...")
        self.tokenized_corpus = [tokenize(text) for text in self.texts]
        self.bm25 = BM25Okapi(self.tokenized_corpus)

        self.embedding_model = embedding_model

    def search_dense(self, query: str, k: int = 10) -> list[tuple[str, float]]:
        """Dense retrieval using cosine similarity"""
        query_emb = self.embedding_model.encode([query], show_progress_bar=False)[0]
        query_emb = query_emb / np.linalg.norm(query_emb)

        # Cosine similarity
        similarities = np.dot(self.embeddings_norm, query_emb)

        # Top-k
        top_indices = np.argsort(similarities)[::-1][:k]
        return [(self.chunk_ids[i], float(similarities[i])) for i in top_indices]

    def search_sparse(self, query: str, k: int = 10) -> list[tuple[str, float]]:
        """Sparse retrieval using BM25"""
        query_tokens = tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        # Top-k
        top_indices = np.argsort(scores)[::-1][:k]
        return [(self.chunk_ids[i], float(scores[i])) for i in top_indices]

    def search_hybrid_rrf(self, query: str, k: int = 10, retrieval_k: int = 20) -> list[tuple[str, float]]:
        """
        Hybrid retrieval using Reciprocal Rank Fusion (RRF).
        Over-retrieves from each source (retrieval_k), then fuses to final k.

        RRF score = sum(1 / (rrf_k + rank)) across all sources
        """
        rrf_k = 60  # Standard RRF constant

        # Get more results from each source
        dense_results = self.search_dense(query, k=retrieval_k)
        sparse_results = self.search_sparse(query, k=retrieval_k)

        # Calculate RRF scores
        rrf_scores = defaultdict(float)

        for rank, (chunk_id, _) in enumerate(dense_results):
            rrf_scores[chunk_id] += 1.0 / (rrf_k + rank + 1)  # rank is 0-indexed

        for rank, (chunk_id, _) in enumerate(sparse_results):
            rrf_scores[chunk_id] += 1.0 / (rrf_k + rank + 1)

        # Sort by RRF score and return top k
        sorted_results = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_results[:k]


def compute_mrr(results: list[tuple[str, float]], relevant_chunk_ids: set[str]) -> float:
    """Mean Reciprocal Rank - position of first relevant result"""
    for rank, (chunk_id, _) in enumerate(results, 1):
        if chunk_id in relevant_chunk_ids:
            return 1.0 / rank
    return 0.0


def compute_recall_at_k(results: list[tuple[str, float]], relevant_chunk_ids: set[str]) -> float:
    """Recall@K - fraction of relevant items found in top K"""
    if not relevant_chunk_ids:
        return 0.0
    retrieved_ids = {chunk_id for chunk_id, _ in results}
    found = len(retrieved_ids & relevant_chunk_ids)
    return found / len(relevant_chunk_ids)


def compute_ndcg(results: list[tuple[str, float]], relevant_chunk_ids: set[str]) -> float:
    """Normalized Discounted Cumulative Gain"""
    def dcg(relevances):
        return sum(rel / math.log2(i + 2) for i, rel in enumerate(relevances))

    # Binary relevance: 1 if relevant, 0 otherwise
    relevances = [1 if chunk_id in relevant_chunk_ids else 0 for chunk_id, _ in results]

    actual_dcg = dcg(relevances)

    # Ideal DCG: all relevant items at top
    num_relevant = min(len(relevant_chunk_ids), len(results))
    ideal_relevances = [1] * num_relevant + [0] * (len(results) - num_relevant)
    ideal_dcg = dcg(ideal_relevances)

    if ideal_dcg == 0:
        return 0.0

    return min(actual_dcg / ideal_dcg, 1.0)


def get_relevant_chunks(region_id: str, chunks: list) -> set[str]:
    """
    Find chunk IDs that match a region.
    A chunk matches if its section_hierarchy overlaps with the region's section.
    """
    relevant = set()

    # Extract section name from region_id (e.g., "cybersecurity_2025_sec1" -> look for that section)
    for chunk in chunks:
        # Check if chunk's heading or hierarchy relates to the region
        chunk_region_prefix = f"{chunk.doc_id}_"

        # Simple matching: if the region_id starts with the chunk's doc_id
        # and the chunk covers similar content
        if region_id.startswith(chunk.doc_id.replace("cyber_", "")):
            # This chunk is from the same document as the region
            # Mark it as potentially relevant (we'll refine this)
            relevant.add(chunk.chunk_id)

    return relevant


def load_query_pairs_and_chunks():
    """Load query-region pairs and chunks"""
    # Load query-region pairs
    pairs_path = Path("data/eval/query_region_pairs.json")
    with open(pairs_path) as f:
        query_pairs = json.load(f)

    # Load region definitions to map region_id to section info
    regions_2025_path = Path("data/regions/cybersecurity_2025_regions.json")
    with open(regions_2025_path) as f:
        regions_2025 = {r["region_id"]: r for r in json.load(f)}

    # Chunk the 2025 document (what we're searching)
    chunker = FDAChunker(
        Path("data/raw/cybersecurity_2023.pdf"),
        "cybersecurity_2025",
        "2025"
    )
    chunks = chunker.chunk_parent_child()

    return query_pairs, regions_2025, chunks


def map_regions_to_chunks(relevant_regions: list[dict], chunks: list) -> set[str]:
    """
    Map a list of relevant regions to chunk IDs based on page overlap.
    """
    relevant = set()

    # Collect all pages from relevant regions
    relevant_pages = set()
    for region in relevant_regions:
        relevant_pages.update(region.get("pages", []))

    # Find chunks that overlap with these pages
    for chunk in chunks:
        chunk_pages = set(chunk.pages)
        if chunk_pages & relevant_pages:
            relevant.add(chunk.chunk_id)

    return relevant


def main():
    print("=" * 60)
    print("Retrieval Strategy Evaluation")
    print("=" * 60)
    print(f"Embedding model: {EMBEDDING_MODEL}")

    # Load data
    print("\nLoading data...")
    query_pairs, regions_2025, chunks = load_query_pairs_and_chunks()
    print(f"  Queries: {len(query_pairs)}")
    print(f"  Chunks: {len(chunks)}")

    # Filter to queries with 2025 regions (since we're searching 2025 doc)
    queries_2025 = []
    for q in query_pairs:
        regions_2025_only = [r for r in q.get("relevant_regions", [])
                            if r.get("doc_id") == "cybersecurity_2025"]
        if regions_2025_only:
            queries_2025.append({
                "query": q["query"],
                "relevant_regions": regions_2025_only
            })
    print(f"  2025 queries: {len(queries_2025)}")

    # Load embedding model
    print(f"\nLoading embedding model...")
    model = SentenceTransformer(EMBEDDING_MODEL)

    # Build index
    print("\nBuilding retrieval index...")
    index = RetrievalIndex(chunks, model)

    # Evaluation settings
    K = 10

    # Strategies to test
    strategies = {
        "dense": lambda q: index.search_dense(q, k=K),
        "sparse_bm25": lambda q: index.search_sparse(q, k=K),
        "hybrid_rrf": lambda q: index.search_hybrid_rrf(q, k=K, retrieval_k=K*2),
    }

    # Run evaluation
    print(f"\nEvaluating with K={K}...")
    results = {}

    for strategy_name, search_fn in strategies.items():
        print(f"\n  Testing {strategy_name}...")

        mrr_scores = []
        recall_scores = []
        ndcg_scores = []

        for qp in queries_2025:
            query = qp["query"]
            relevant_regions = qp["relevant_regions"]

            # Get relevant chunks for these regions
            relevant_chunks = map_regions_to_chunks(relevant_regions, chunks)

            if not relevant_chunks:
                continue

            # Search
            search_results = search_fn(query)

            # Compute metrics
            mrr_scores.append(compute_mrr(search_results, relevant_chunks))
            recall_scores.append(compute_recall_at_k(search_results, relevant_chunks))
            ndcg_scores.append(compute_ndcg(search_results, relevant_chunks))

        results[strategy_name] = {
            "mrr": np.mean(mrr_scores),
            "recall_at_k": np.mean(recall_scores),
            "ndcg": np.mean(ndcg_scores),
            "num_queries": len(mrr_scores),
        }

        print(f"    MRR: {results[strategy_name]['mrr']:.3f}")
        print(f"    Recall@{K}: {results[strategy_name]['recall_at_k']:.3f}")
        print(f"    NDCG: {results[strategy_name]['ndcg']:.3f}")

    # Summary table
    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)
    print(f"\n{'Strategy':<15} {'MRR':>8} {'Recall@K':>10} {'NDCG':>8}")
    print("-" * 45)

    for strategy_name, metrics in results.items():
        print(f"{strategy_name:<15} {metrics['mrr']:>8.3f} {metrics['recall_at_k']:>10.3f} {metrics['ndcg']:>8.3f}")

    # Find winner
    best_strategy = max(results.items(), key=lambda x: x[1]['mrr'])
    print(f"\n→ Best by MRR: {best_strategy[0]} ({best_strategy[1]['mrr']:.3f})")

    # Save results
    output_path = Path("data/eval/retrieval_eval_results.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()
