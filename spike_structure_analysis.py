"""
Spike 1b: Deeper structure analysis
Focus on section headers and document hierarchy
"""

import pdfplumber
import fitz  # pymupdf
from pathlib import Path
import re

DATA_DIR = Path("data/raw")
PDF_2014 = DATA_DIR / "cybersecurity_2014.pdf"
PDF_2023 = DATA_DIR / "cybersecurity_2023.pdf"


def get_full_text(pdf_path, library="pymupdf"):
    """Get full text from PDF"""
    if library == "pymupdf":
        doc = fitz.open(pdf_path)
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
    else:
        with pdfplumber.open(pdf_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    return text


def find_section_headers(text):
    """Find all section headers in FDA guidance format"""
    headers = []

    # Pattern 1: Roman numeral sections (I., II., III., IV., V., VI., VII., VIII., IX., X.)
    roman = r'^(I{1,3}|IV|V|VI{1,3}|VII|VIII|IX|X)\.\s+(.+)$'

    # Pattern 2: Letter subsections (A., B., C., etc.)
    letter = r'^([A-Z])\.\s+(.+)$'

    # Pattern 3: Numbered subsections (1., 2., 3., etc. at start of line)
    numbered = r'^(\d+)\.\s+([A-Z].+)$'

    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue

        # Check Roman numeral
        match = re.match(roman, line)
        if match:
            headers.append({
                "type": "section",
                "marker": match.group(1),
                "title": match.group(2),
                "full": line
            })
            continue

        # Check letter subsection
        match = re.match(letter, line)
        if match and len(line) < 150:  # Avoid matching body text
            headers.append({
                "type": "subsection",
                "marker": match.group(1),
                "title": match.group(2),
                "full": line
            })
            continue

    return headers


def analyze_structure(pdf_path):
    """Analyze document structure"""
    print(f"\n{'='*60}")
    print(f"STRUCTURE ANALYSIS: {pdf_path.name}")
    print(f"{'='*60}")

    # Use pymupdf for this analysis (slightly more raw text)
    text = get_full_text(pdf_path, "pymupdf")

    # Find headers
    headers = find_section_headers(text)

    # Group by type
    sections = [h for h in headers if h["type"] == "section"]
    subsections = [h for h in headers if h["type"] == "subsection"]

    print(f"\nFound {len(sections)} main sections:")
    for s in sections:
        print(f"  {s['marker']}. {s['title'][:60]}...")

    print(f"\nFound {len(subsections)} subsections (A., B., etc.)")

    # Show Table of Contents equivalent
    print(f"\n--- Document Outline ---")
    current_section = None
    for h in headers:
        if h["type"] == "section":
            current_section = h["marker"]
            print(f"\n{h['marker']}. {h['title']}")
        elif h["type"] == "subsection" and current_section:
            print(f"    {h['marker']}. {h['title'][:50]}...")

    return headers


def compare_structures():
    """Compare structure between 2014 and 2023 docs"""
    print("\n" + "="*60)
    print("COMPARING DOCUMENT STRUCTURES")
    print("="*60)

    headers_2014 = analyze_structure(PDF_2014)
    headers_2023 = analyze_structure(PDF_2023)

    # Compare section titles
    sections_2014 = [h for h in headers_2014 if h["type"] == "section"]
    sections_2023 = [h for h in headers_2023 if h["type"] == "section"]

    print("\n" + "="*60)
    print("SECTION COMPARISON")
    print("="*60)

    print(f"\n2014 sections: {len(sections_2014)}")
    print(f"2023 sections: {len(sections_2023)}")

    print("\n--- Section Titles Side by Side ---")
    max_sections = max(len(sections_2014), len(sections_2023))
    for i in range(max_sections):
        s14 = sections_2014[i]["title"][:35] if i < len(sections_2014) else "(none)"
        s23 = sections_2023[i]["title"][:35] if i < len(sections_2023) else "(none)"
        print(f"{i+1}. {s14:<38} | {s23}")


if __name__ == "__main__":
    compare_structures()
