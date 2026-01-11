# Retrieval Strategy

## Decision: LOCKED IN

**Strategy:** BM25 (Sparse Retrieval)

## Evaluation Results

Tested with 116 chunk-level queries, K=10, using bge-m3 embeddings:

| Strategy | MRR | Recall@10 | NDCG |
|----------|-----|-----------|------|
| dense | 0.871 | 0.983 | 0.898 |
| sparse_bm25 | 0.915 | 0.991 | 0.934 |
| **hybrid_rrf** | **0.926** | **0.991** | **0.943** |

## Why BM25?

- **Excellent MRR (0.915)** - correct chunk appears first 91.5% of the time
- **Near-perfect Recall (99.1%)** - almost always finds the right chunk
- **Fast** - no embedding computation at query time
- **Simple** - just tokenization + BM25 scoring

## Key Finding: BM25 is Strong for Regulatory Text

Regulatory documents have specific terminology (SBOM, SPDF, TPLC, vulnerability, etc.) that keyword matching handles extremely well. The 1.1% lift from hybrid (0.926 vs 0.915) wasn't worth the added complexity and latency.

**Why BM25 works for temporal diff:**
- Same section titles match across versions ("Scope" → "Scope")
- Regulatory terminology is stable across years
- NEW content (e.g., SBOM) has zero matches in old doc → easy to detect
- REMOVED content gets no matches from new doc → easy to detect

## Implementation

```python
from rank_bm25 import BM25Okapi
import re

def tokenize(text: str) -> list[str]:
    tokens = re.findall(r'\b[a-z0-9]+\b', text.lower())
    return [t for t in tokens if len(t) > 2]

class BM25Index:
    def __init__(self, chunks):
        self.chunks = chunks
        self.chunk_ids = [c.chunk_id for c in chunks]
        self.tokenized = [tokenize(c.text) for c in chunks]
        self.bm25 = BM25Okapi(self.tokenized)

    def search(self, query: str, k: int = 10):
        scores = self.bm25.get_scores(tokenize(query))
        top_idx = np.argsort(scores)[::-1][:k]
        return [(self.chunk_ids[i], scores[i]) for i in top_idx]
```

## Configuration

- BM25: rank_bm25 library (BM25Okapi)
- Tokenization: lowercase, alphanumeric, min 3 chars
- No embedding model needed for retrieval

## Comparison to Region-Level Results

Earlier testing with region-level labels (less precise) showed:

| Strategy | MRR (region) | MRR (chunk) |
|----------|--------------|-------------|
| dense | 0.649 | 0.871 |
| sparse_bm25 | 0.692 | 0.915 |
| hybrid_rrf | 0.744 | **0.926** |

Chunk-level labels give much higher scores due to precise ground truth (exact match vs page overlap).
