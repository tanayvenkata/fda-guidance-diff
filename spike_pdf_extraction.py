"""
Spike 1: PDF Extraction Comparison
Compare pdfplumber vs pymupdf on FDA guidance documents
"""

import pdfplumber
import fitz  # pymupdf
from pathlib import Path

DATA_DIR = Path("data/raw")
PDF_2014 = DATA_DIR / "cybersecurity_2014.pdf"
PDF_2023 = DATA_DIR / "cybersecurity_2023.pdf"


def extract_with_pdfplumber(pdf_path):
    """Extract text using pdfplumber"""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({
                "page_num": i + 1,
                "text": text,
                "chars": len(text),
                "tables": len(page.extract_tables() or [])
            })
    return pages


def extract_with_pymupdf(pdf_path):
    """Extract text using pymupdf"""
    pages = []
    doc = fitz.open(pdf_path)
    for i, page in enumerate(doc):
        text = page.get_text()
        pages.append({
            "page_num": i + 1,
            "text": text,
            "chars": len(text),
        })
    doc.close()
    return pages


def compare_extractions(pdf_path):
    """Compare both extraction methods on a single PDF"""
    print(f"\n{'='*60}")
    print(f"PDF: {pdf_path.name}")
    print(f"{'='*60}")

    # Extract with both
    plumber_pages = extract_with_pdfplumber(pdf_path)
    mupdf_pages = extract_with_pymupdf(pdf_path)

    print(f"\nPage count - pdfplumber: {len(plumber_pages)}, pymupdf: {len(mupdf_pages)}")

    total_plumber = sum(p["chars"] for p in plumber_pages)
    total_mupdf = sum(p["chars"] for p in mupdf_pages)
    print(f"Total chars - pdfplumber: {total_plumber:,}, pymupdf: {total_mupdf:,}")

    # Show first page comparison
    print(f"\n--- First Page Sample (pdfplumber) ---")
    print(plumber_pages[0]["text"][:1000])

    print(f"\n--- First Page Sample (pymupdf) ---")
    print(mupdf_pages[0]["text"][:1000])

    # Check structure preservation - look for section headers
    print(f"\n--- Structure Check: Looking for section patterns ---")

    plumber_full = "\n".join(p["text"] for p in plumber_pages)
    mupdf_full = "\n".join(p["text"] for p in mupdf_pages)

    # Look for Roman numeral sections (common in FDA docs)
    import re
    roman_pattern = r'\n(I{1,3}|IV|V|VI{1,3})\.\s+[A-Z]'

    plumber_sections = re.findall(roman_pattern, plumber_full)
    mupdf_sections = re.findall(roman_pattern, mupdf_full)

    print(f"Roman numeral sections found - pdfplumber: {len(plumber_sections)}, pymupdf: {len(mupdf_sections)}")

    # Look for numbered lists
    numbered_pattern = r'\n\d+\.\s+[A-Z]'
    plumber_numbered = len(re.findall(numbered_pattern, plumber_full))
    mupdf_numbered = len(re.findall(numbered_pattern, mupdf_full))

    print(f"Numbered list items found - pdfplumber: {plumber_numbered}, pymupdf: {mupdf_numbered}")

    return {
        "pdfplumber": plumber_pages,
        "pymupdf": mupdf_pages
    }


if __name__ == "__main__":
    print("FDA Guidance PDF Extraction Comparison")
    print("="*60)

    # Test on 2014 (smaller, simpler)
    results_2014 = compare_extractions(PDF_2014)

    # Test on 2023 (larger, more complex)
    results_2023 = compare_extractions(PDF_2023)

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print("\nKey questions answered:")
    print("1. Do both libraries extract the same amount of content?")
    print("2. Which preserves document structure (sections, lists) better?")
    print("3. Any obvious quality differences in the output?")
