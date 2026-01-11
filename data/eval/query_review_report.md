# Synthetic Query Review Report

**Date:** 2026-01-10
**Total Queries Reviewed:** 122

## Overview
A review of the synthetic queries generated for the FDA guidance retrieval system was conducted to identify vague, meta-structural, or low-quality questions.

## Summary of Findings
- **Quality**: The majority of queries are high-quality and content-focused.
- **Issues**: A small set of queries (approx. 7%) were found to be "Too Meta" (asking about document structure, page numbers, or section titles rather than content) or overly specific to the document outline.

## Flagged Queries and Actions

| Index | Original Question | Issue | Action | Proposed Fix |
|---|---|---|---|---|
| 0 | What are the key sections outlined in the document regarding cybersecurity, starting with 'A Secure Product Development Framework (SPDF)'? | TOO META | **DELETE** | - |
| 1 | Which specific cybersecurity risk management topics are detailed under Section V.A, such as 'Threat Modeling' and 'Cybersecurity Risk Assessment'? | PHRASE | **REWRITE** | "What cybersecurity risk management topics are detailed in Section V.A?" |
| 2 | What is listed as the sixth item under 'TPLC Security Risk Management' in the document's outline? | TOO META | **DELETE** | - |
| 4 | Which section addresses the Software Bill of Materials (SBOM) and what is its corresponding section number? | TOO META | **REWRITE** | "What are the requirements for the Software Bill of Materials (SBOM)?" |
| 6 | What is the section title for this portion of the FDA cybersecurity guidance document? | TOO META | **DELETE** | - |
| 7 | Which specific section of the cybersecurity guidance does this particular chunk belong to? | TOO META | **DELETE** | - |
| 8 | Where in the document is the 'Introduction' located for this FDA cybersecurity guidance? | TOO META | **DELETE** | - |
| 36 | What is the title of Section V in the FDA cybersecurity guidance document? | TOO META | **DELETE** | - |

## Recommendations
- **Adopt Cleaned Dataset**: Use `data/eval/chunk_queries_cleaned.json` which excludes the deleted items and includes the rewritten ones.
- **Future Improvements**: Adjust the synthetic generation prompt to explicitly forbid questions about "section titles", "page numbers", or "outlines".
