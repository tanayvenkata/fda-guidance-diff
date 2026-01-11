# Embedding Strategy

## Decision: LOCKED IN

**Model:** `BAAI/bge-m3`

## Evaluation Results

### Round 1: Region-Level Labels (71 queries)

Initial testing with region-level ground truth (page overlap matching):

| Model | MRR | Recall@10 | NDCG | Size |
|-------|-----|-----------|------|------|
| bge-large-en-v1.5 | 0.890 | 0.840 | 0.849 | 1.3GB |
| bge-m3 | 0.866 | 0.858 | 0.858 | 568MB |
| bge-base-en-v1.5 | 0.862 | 0.840 | 0.843 | 440MB |
| all-MiniLM-L6-v2 | 0.836 | 0.870 | 0.831 | 80MB |

### Round 2: Chunk-Level Labels (116 queries) ✅ FINAL

Re-evaluated with precise chunk-level ground truth (exact chunk_id match):

| Model | MRR | Recall@10 | NDCG | Size |
|-------|-----|-----------|------|------|
| **bge-m3** | **0.871** | **0.983** | **0.898** | 568MB |
| bge-large-en-v1.5 | 0.832 | 0.966 | 0.866 | 1.3GB |
| bge-base-en-v1.5 | 0.828 | 0.983 | 0.866 | 440MB |
| all-MiniLM-L6-v2 | 0.790 | 0.931 | 0.825 | 80MB |

## Why bge-m3?

- **Best MRR (0.871)** with precise chunk-level labels
- **Best Recall@10 (0.983)** - finds the right chunk 98% of the time
- **Best NDCG (0.898)** - overall ranking quality
- **Smaller than bge-large** (568MB vs 1.3GB)

## Key Learning: Label Precision Matters

Region-level labels (page overlap) gave different results than chunk-level labels (exact match):

| Model | MRR (region) | MRR (chunk) |
|-------|--------------|-------------|
| bge-large | 0.890 | 0.832 |
| bge-m3 | 0.866 | **0.871** |

The winner changed when using more precise ground truth. Lesson: invest in precise labeling before locking decisions.

## Configuration

In `.env`:
```
EMBEDDING_MODEL=BAAI/bge-m3
```

## Retrieval Strategy

**Simple dense retrieval** (baseline):
- Cosine similarity
- Top-K retrieval

Testing: dense vs sparse (BM25) vs hybrid (RRF) - see retrieval evaluation.
