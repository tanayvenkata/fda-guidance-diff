"""
Spike 3: Alignment Validation Against Known Changes
Test if system would detect documented changes from law firm analysis
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv
import fitz

load_dotenv()

DATA_DIR = Path("data/raw")
PDF_2014 = DATA_DIR / "cybersecurity_2014.pdf"
PDF_2023 = DATA_DIR / "cybersecurity_2023.pdf"

# Known changes from King & Spalding analysis
KNOWN_CHANGES = [
    {
        "name": "Secure Product Development Framework (SPDF)",
        "type": "NEW",
        "search_terms": ["SPDF", "Secure Product Development Framework"],
        "expected_2014": False,
        "expected_2023": True,
    },
    {
        "name": "Software Bill of Materials (SBOM)",
        "type": "NEW",
        "search_terms": ["SBOM", "Software Bill of Materials"],
        "expected_2014": False,
        "expected_2023": True,
    },
    {
        "name": "AI/ML Coverage",
        "type": "NEW",
        "search_terms": ["AI/ML", "artificial intelligence", "machine learning"],
        "expected_2014": False,
        "expected_2023": True,
    },
    {
        "name": "Vulnerability/Penetration Testing",
        "type": "NEW/EXPANDED",
        "search_terms": ["penetration test", "vulnerability test"],
        "expected_2014": False,
        "expected_2023": True,
    },
    {
        "name": "Cybersecurity Management Plan",
        "type": "RENAMED",
        "search_terms": ["Cybersecurity Management Plan", "vulnerability management plan"],
        "expected_2014": False,  # May have general "management" but not this specific term
        "expected_2023": True,
    },
]


def extract_text(pdf_path):
    """Extract full text from PDF"""
    doc = fitz.open(pdf_path)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def search_for_term(text, term):
    """Search for term in text, return count and context snippets"""
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    matches = list(pattern.finditer(text))

    snippets = []
    for match in matches[:3]:  # Max 3 snippets
        start = max(0, match.start() - 100)
        end = min(len(text), match.end() + 100)
        snippet = text[start:end].replace('\n', ' ')
        snippets.append(f"...{snippet}...")

    return len(matches), snippets


def validate_change(change, text_2014, text_2023):
    """Validate a single known change"""
    print(f"\n{'='*60}")
    print(f"Testing: {change['name']}")
    print(f"Expected type: {change['type']}")
    print(f"{'='*60}")

    found_2014 = False
    found_2023 = False

    for term in change['search_terms']:
        count_2014, snippets_2014 = search_for_term(text_2014, term)
        count_2023, snippets_2023 = search_for_term(text_2023, term)

        print(f"\nTerm: '{term}'")
        print(f"  2014: {count_2014} occurrences")
        print(f"  2023: {count_2023} occurrences")

        if count_2014 > 0:
            found_2014 = True
            print(f"  2014 snippet: {snippets_2014[0][:150]}...")
        if count_2023 > 0:
            found_2023 = True
            print(f"  2023 snippet: {snippets_2023[0][:150]}...")

    # Validate against expectations
    print(f"\n--- Validation ---")
    correct = True

    if change['expected_2014'] and not found_2014:
        print(f"  ✗ Expected to find in 2014, but didn't")
        correct = False
    elif not change['expected_2014'] and found_2014:
        print(f"  ⚠ Found in 2014 unexpectedly (may be minor mention)")
    else:
        print(f"  ✓ 2014 presence matches expectation")

    if change['expected_2023'] and not found_2023:
        print(f"  ✗ Expected to find in 2023, but didn't")
        correct = False
    elif not change['expected_2023'] and found_2023:
        print(f"  ⚠ Found in 2023 unexpectedly")
    else:
        print(f"  ✓ 2023 presence matches expectation")

    # Would alignment detect this?
    if not found_2014 and found_2023:
        print(f"\n  → ALIGNMENT VERDICT: Would detect as NEW content (no match in old doc)")
    elif found_2014 and found_2023:
        print(f"\n  → ALIGNMENT VERDICT: Would flag as MODIFIED (exists in both, needs diff)")
    elif found_2014 and not found_2023:
        print(f"\n  → ALIGNMENT VERDICT: Would detect as REMOVED content")
    else:
        print(f"\n  → ALIGNMENT VERDICT: Not detected in either doc")

    return correct


def main():
    print("="*60)
    print("Spike 3: Alignment Validation Against Known Changes")
    print("="*60)
    print("\nTesting against documented changes from King & Spalding analysis")

    # Extract texts
    text_2014 = extract_text(PDF_2014)
    text_2023 = extract_text(PDF_2023)

    print(f"\n2014 document: {len(text_2014):,} chars")
    print(f"2023 document: {len(text_2023):,} chars")

    # Validate each known change
    results = []
    for change in KNOWN_CHANGES:
        result = validate_change(change, text_2014, text_2023)
        results.append((change['name'], result))

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    passed = sum(1 for _, r in results if r)
    print(f"\nValidation results: {passed}/{len(results)} changes detected correctly")

    for name, result in results:
        status = "✓" if result else "✗"
        print(f"  {status} {name}")

    print("\n--- Conclusion ---")
    if passed >= len(results) * 0.8:
        print("✓ Alignment approach would catch most documented changes")
    else:
        print("⚠ May need refinement to catch all documented changes")


if __name__ == "__main__":
    main()
