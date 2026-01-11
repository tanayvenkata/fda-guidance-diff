# Spike 1: PDF Extraction Findings

## Summary

Both pdfplumber and pymupdf work well for FDA guidance PDFs. Either is viable.

## Key Metrics

| Metric | 2014 Doc | 2023 Doc |
|--------|----------|----------|
| Pages | 9 | 64 |
| Chars (pdfplumber) | 16,978 | 185,420 |
| Chars (pymupdf) | 17,544 | 189,493 |

pymupdf extracts ~3% more characters (preserves more whitespace/line breaks).

## Critical Finding: Different Section Numbering Styles

**2014 document uses Arabic numerals:**
```
1. Introduction
2. Scope
3. Definitions
4. Cybersecurity Functions
5. Recommendations
6. General Documentation Requirements
```

**2023 document uses Roman numerals:**
```
I. Introduction
II. Scope
III. Background
IV. General Principles
V. Using an SPDF to Manage Cybersecurity Risks
VI. Cybersecurity Transparency
VII. Cyber Devices
```

**Implication:** Chunking/alignment logic must handle both numbering styles. Can't rely on Roman numerals alone.

## Note on Data

The "2023" PDF (media/119933) is actually the **June 2025 version** - FDA updates the same URL with new versions. This is fine for our purposes (comparing 2014→2025 shows even more dramatic changes).

## Structure Differences

| Aspect | 2014 | 2023/2025 |
|--------|------|-----------|
| Page count | 9 | 64 |
| Section style | Arabic (1, 2, 3) | Roman (I, II, III) |
| Has TOC | No | Yes (with page refs) |
| Subsections | Minimal | Extensive (A, B, C) |
| Appendices | No | Yes |

## Recommendation

**Use pymupdf** - slightly more raw text preserved, good enough structure. The extraction itself isn't the hard part.

**Real challenge:** Section alignment between documents with different structures. The 2014 doc has 6 sections, the 2025 doc has 7+ with completely different organization. This is a restructuring + expansion, not just edits.

## Next Spike

Spike 2: Try embedding chunks and see similarity scores between "same topic" content across the versions.
