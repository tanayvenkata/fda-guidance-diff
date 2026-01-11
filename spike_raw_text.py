"""
Look at raw text to understand document structure
"""

import fitz
from pathlib import Path

DATA_DIR = Path("data/raw")
PDF_2014 = DATA_DIR / "cybersecurity_2014.pdf"
PDF_2023 = DATA_DIR / "cybersecurity_2023.pdf"


def show_pages(pdf_path, pages_to_show=3):
    """Show first N pages of text"""
    doc = fitz.open(pdf_path)
    print(f"\n{'='*60}")
    print(f"RAW TEXT: {pdf_path.name}")
    print(f"{'='*60}")

    for i in range(min(pages_to_show, len(doc))):
        page = doc[i]
        text = page.get_text()
        print(f"\n--- PAGE {i+1} ---")
        print(text[:2000] if len(text) > 2000 else text)
        print("..." if len(text) > 2000 else "")

    doc.close()


show_pages(PDF_2014, 4)  # Show first 4 pages of 2014 to see structure
