# Spike 2: Embedding Similarity Findings

## Summary

Embeddings successfully find related content across document versions despite structural changes.

## Results

| Metric | Value |
|--------|-------|
| 2014 chunks | 19 |
| 2023 chunks | 43 |
| Mean best-match similarity | 0.784 |
| Min similarity | 0.685 |
| Max similarity | 0.931 |

## Similarity Distribution

- **High (>0.75):** 13/19 chunks (68%)
- **Medium (0.5-0.75):** 6/19 chunks (32%)
- **Low (<0.5):** 0/19 chunks (0%)

## Key Matches

| 2014 Section | 2023 Match | Similarity |
|--------------|------------|------------|
| 2. Scope | II. Scope | 0.883 |
| 4. General Principles | IV. General Principles | 0.876 |
| 1. Introduction | I. Introduction | 0.870 |
| 5. Cybersecurity Functions | V. Using SPDF... | 0.850 |
| Title page | Title page | 0.931 |

## Observations

1. **Section alignment works** - Same-topic sections across documents have 0.85+ similarity
2. **Numbering style doesn't matter** - Arabic (1, 2, 3) matches Roman (I, II, III) based on content
3. **Standards references score lower** - Specific document citations (IEC standards) have ~0.7 similarity, makes sense since they're references not concepts
4. **Chunking matters** - Current simple section-based chunking works but could be improved

## Implications for Pipeline

- Embedding similarity is viable for cross-document alignment
- Threshold of 0.75 seems reasonable for "same topic" detection
- Below 0.5 would indicate truly unrelated content (didn't see any)
- May need better chunking to capture subsections

## Model Used

`BAAI/bge-base-en-v1.5` via sentence-transformers

## Verdict

✅ **Spike passed** - Embeddings can align related content across restructured documents
