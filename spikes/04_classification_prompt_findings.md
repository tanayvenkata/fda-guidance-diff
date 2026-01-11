# Spike 4: Classification Prompt Findings

## Summary

Classification prompt works, with 60% exact match and 100% valid JSON output. "Failures" are debatable edge cases.

## Results

| Test | Expected | Got | Correct? |
|------|----------|-----|----------|
| SBOM Requirements | NEW_REQUIREMENT | NEW_REQUIREMENT | ✓ |
| Scope Section | EXPANDED | EXPANDED | ✓ |
| Cybersecurity Definition | CLARIFICATION | EXPANDED | ✗ (debatable) |
| Standards List | REMOVED | REMOVED | ✓ |
| Security Functions | STRICTER | NEW_REQUIREMENT | ✗ (debatable) |

**Accuracy:** 3/5 (60%)
**JSON validity:** 5/5 (100%)

## Analysis of "Failures"

### Test 3: CLARIFICATION vs EXPANDED
- **My expectation:** CLARIFICATION (same meaning, clearer language)
- **Model's reasoning:** EXPANDED (adds CIA triad concepts not in original)
- **Verdict:** Model is arguably correct - new version adds "confidentiality, integrity, and availability" which are new concepts, not just clearer wording

### Test 5: STRICTER vs NEW_REQUIREMENT
- **My expectation:** STRICTER (same topic, higher bar)
- **Model's reasoning:** NEW_REQUIREMENT (SPDF is a new framework replacing old approach)
- **Verdict:** Model is arguably correct - SPDF is architecturally different, not just "stricter version" of old recommendations

## Observations

1. **JSON output is consistent** - All 5 responses parsed correctly
2. **Model provides reasoning** - Summaries are clear and defensible
3. **Taxonomy boundaries are fuzzy** - CLARIFICATION vs EXPANDED, STRICTER vs NEW_REQUIREMENT have overlap
4. **High confidence scores** - Model is confident in its classifications (0.9-1.0)

## Implications

1. **Prompt works** - Basic classification is functional
2. **Taxonomy may need refinement** - Some categories overlap
3. **Human review needed** - Edge cases require judgment
4. **Few-shot examples could help** - Adding examples for each category would reduce ambiguity

## Model Used

`google/gemini-2.5-flash` via OpenRouter

## Recommendations

1. Consider merging overlapping categories:
   - CLARIFICATION + EDITORIAL → "MINOR_CHANGE"
   - STRICTER + NEW_REQUIREMENT → could be handled by checking if old content exists

2. Add few-shot examples to prompt for borderline cases

3. Include confidence thresholds - low confidence = human review

## Verdict

✅ **Spike passed** - Classification prompt produces valid, defensible output. Some taxonomy refinement recommended but not blocking.
