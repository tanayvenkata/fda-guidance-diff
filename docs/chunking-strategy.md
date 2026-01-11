# Chunking Strategy Decisions

## Overview

Before choosing a chunking method, we create **region-level labels** as stable ground truth. This lets us test different chunking strategies against the same evaluation set.

## Region Label Structure

```json
{
  "doc_id": "cybersecurity_2014",
  "region_id": "2014_sec2",
  "section_hierarchy": ["2. Scope"],
  "pages": [2],
  "char_range": [1500, 2800],
  "heading_text": "2. Scope"
}
```

### Fields

| Field | Purpose | Stability |
|-------|---------|-----------|
| `doc_id` | Which document | Permanent |
| `region_id` | Unique identifier | Permanent |
| `section_hierarchy` | Nested path, e.g. `["IV. General Principles", "A. Security"]` | Stable |
| `pages` | Page range | Stable |
| `char_range` | Position in extracted text | Stable per extraction |
| `heading_text` | Actual header text | Human readable |

### Why These Fields

- **Cross-version alignment:** Match "2. Scope" to "II. Scope" by query, not ID
- **NEW content detection:** Region in 2025 with no match in 2014
- **REMOVED content detection:** Region in 2014 with no match in 2025
- **Chunking-agnostic:** Test any chunking strategy against same labels

## Section Hierarchy

FDA docs have nested structure:

```
II. Scope                          ← Level 1
III. Background                    ← Level 1
IV. General Principles             ← Level 1
    A. Security Architecture       ← Level 2
    B. Threat Modeling             ← Level 2
        1. Risk Assessment         ← Level 3
```

Captured as array: `["IV. General Principles", "B. Threat Modeling"]`

## Document Formats

| Document | Section Style | Example |
|----------|---------------|---------|
| Cybersecurity 2014 | Arabic numerals | `1. Introduction`, `2. Scope` |
| Cybersecurity 2025 | Roman numerals | `I. Introduction`, `II. Scope` |

Region extractor handles both formats.

## Query-Region Pairs

Evaluation pairs look like:

```json
{
  "query": "What are the SBOM requirements?",
  "relevant_regions": [
    {"doc_id": "cybersecurity_2025", "region_id": "2025_sec7c3"}
  ],
  "notes": "NEW content - no equivalent in 2014"
}
```

```json
{
  "query": "What is the scope of the guidance?",
  "relevant_regions": [
    {"doc_id": "cybersecurity_2014", "region_id": "2014_sec2"},
    {"doc_id": "cybersecurity_2025", "region_id": "2025_sec2"}
  ]
}
```

## Evaluation Data Generation

**Approach: Hybrid**

1. **Seed with real queries** - Use King & Spalding documented changes (SBOM, SPDF, etc.)
2. **Synthetic expansion** - Claude generates queries from each region
3. **Spot-check** - Verify 20% for quality

## Chunking Strategies Tested

Four strategies evaluated against 71 query-region pairs:

| Strategy | Description |
|----------|-------------|
| `document_aware` | Split on section headers only |
| `document_aware_split` | Split on headers, split large sections into paragraphs |
| `parent_child` | Index subsections, keep parent reference |
| `fixed_512` | Fixed 512 chars with 50 char overlap (baseline) |

## Evaluation Results

**Test set:** 71 queries, 34 regions
**Embedding model:** BAAI/bge-base-en-v1.5
**Retrieval:** Top-10

| Strategy | Chunks | Avg Size | Hit Rate | MRR | NDCG |
|----------|--------|----------|----------|-----|------|
| **parent_child** | 53 | 1,158 | 100.0% | **0.862** | 0.843 |
| document_aware_split | 140 | 1,426 | 97.2% | 0.861 | 0.822 |
| document_aware | 53 | 3,795 | 100.0% | 0.859 | 0.844 |
| fixed_512 | 545 | 429 | 100.0% | 0.839 | 0.825 |

### Metrics Explained

- **Hit Rate:** Did any top-10 chunk overlap with a relevant region?
- **MRR:** Mean Reciprocal Rank - where did the first relevant chunk appear?
- **NDCG:** Normalized Discounted Cumulative Gain - positions of all relevant results

### Winner: `parent_child`

- Best MRR (0.862) - first relevant chunk appears highest
- 100% hit rate
- Efficient: only 53 chunks vs 545 for fixed baseline
- Good balance of chunk size (1,158 chars avg)

### Key Observations

1. All strategies perform well (MRR 0.84-0.86) - structured docs are forgiving
2. `fixed_512` baseline loses as expected - no structure awareness hurts ranking
3. Scores are close - with 71 queries, ~0.02 MRR difference ≈ 1-2 queries
4. `parent_child` wins on efficiency: same accuracy, fewer chunks

## Decision: LOCKED IN

**Use `parent_child` chunking strategy** for the pipeline.

Rationale:
- Best retrieval quality (MRR 0.862)
- Efficient index (53 chunks)
- Optimal chunk size (1,158 chars avg)
- Preserves document hierarchy in metadata
- Enables "retrieve child, return parent for context" if needed

Note: Top 3 strategies were statistically tied on MRR (<0.3% diff with 71 queries).
Chose parent_child based on practical factors (chunk size, flexibility).

## Chunk Structure

```python
{
    "chunk_id": "cybersecurity_2025_child_5",
    "text": "The actual chunk content...",
    "metadata": {
        "doc_id": "cybersecurity_2025",
        "doc_version": "2025",
        "pages": [10, 11],
        "section_hierarchy": ["IV. General Principles", "A. Security"],
        "heading": "A. Security Architecture",
        "parent_chunk_id": "cybersecurity_2025_parent_3"
    }
}
```

## File Structure

```
data/
├── regions/
│   ├── cybersecurity_2014_regions.json
│   └── cybersecurity_2025_regions.json
└── eval/
    └── query_region_pairs.json
```
