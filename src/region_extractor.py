"""
Region Extractor for FDA Guidance Documents

Extracts stable region labels (sections with page numbers and char ranges)
that can be used to evaluate different chunking strategies.
"""

import json
import re
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional
import fitz  # pymupdf


@dataclass
class Region:
    doc_id: str
    region_id: str
    section_hierarchy: list[str]
    pages: list[int]
    char_range: tuple[int, int]
    heading_text: str
    level: int  # 1 = main section, 2 = subsection, 3 = sub-subsection
    text_preview: str  # First 200 chars for debugging


class RegionExtractor:
    """Extract regions from FDA guidance PDFs"""

    # Patterns for different section styles
    PATTERNS = {
        # Roman numeral main sections: "I.", "II.", "III.", "IV.", etc.
        "roman_main": re.compile(r'^(I{1,3}|IV|V|VI{1,3}|VII|VIII|IX|X)\.\s+(.+)$'),
        # Arabic numeral main sections: "1.", "2.", "3.", etc.
        "arabic_main": re.compile(r'^(\d+)\.\s+([A-Z].+)$'),
        # Letter subsections: "A.", "B.", "C.", etc.
        "letter_sub": re.compile(r'^([A-Z])\.\s+(.+)$'),
        # Numbered sub-subsections: "1.", "2." within a subsection
        "numbered_sub": re.compile(r'^(\d+)\.\s+([A-Z].+)$'),
    }

    def __init__(self, pdf_path: Path, doc_id: str):
        self.pdf_path = pdf_path
        self.doc_id = doc_id
        self.regions: list[Region] = []
        self.full_text = ""
        self.page_char_offsets = []  # Track where each page starts in full_text

    def extract(self) -> list[Region]:
        """Main extraction method"""
        # Step 1: Extract text with page tracking
        self._extract_text_with_pages()

        # Step 2: Find all section headers
        self._find_sections()

        return self.regions

    def _extract_text_with_pages(self):
        """Extract text and track page boundaries"""
        doc = fitz.open(self.pdf_path)
        current_offset = 0

        for page_num, page in enumerate(doc):
            self.page_char_offsets.append(current_offset)
            page_text = page.get_text()
            self.full_text += page_text
            current_offset += len(page_text)

        # Add final offset for end of document
        self.page_char_offsets.append(current_offset)
        doc.close()

    def _get_page_for_offset(self, char_offset: int) -> int:
        """Get page number (1-indexed) for a character offset"""
        for i, offset in enumerate(self.page_char_offsets[:-1]):
            if char_offset < self.page_char_offsets[i + 1]:
                return i + 1
        return len(self.page_char_offsets) - 1

    def _find_sections(self):
        """Find all sections in the document"""
        lines = self.full_text.split('\n')
        current_offset = 0
        current_hierarchy = []
        region_counter = 0

        for line in lines:
            line_stripped = line.strip()
            line_start = current_offset
            current_offset += len(line) + 1  # +1 for newline

            if not line_stripped or len(line_stripped) < 3:
                continue

            # Try to match section patterns
            section_info = self._match_section(line_stripped)

            if section_info:
                level, marker, title = section_info

                # Update hierarchy based on level
                if level == 1:
                    current_hierarchy = [f"{marker}. {title}"]
                elif level == 2:
                    if len(current_hierarchy) >= 1:
                        current_hierarchy = [current_hierarchy[0], f"{marker}. {title}"]
                    else:
                        current_hierarchy = [f"{marker}. {title}"]
                elif level == 3:
                    if len(current_hierarchy) >= 2:
                        current_hierarchy = current_hierarchy[:2] + [f"{marker}. {title}"]
                    else:
                        current_hierarchy.append(f"{marker}. {title}")

                # Find the end of this section (next section start or end of doc)
                section_end = self._find_section_end(line_start, level)

                # Get page range
                start_page = self._get_page_for_offset(line_start)
                end_page = self._get_page_for_offset(section_end)
                pages = list(range(start_page, end_page + 1))

                # Create region
                region_counter += 1
                region_id = f"{self.doc_id}_sec{region_counter}"

                text_preview = self.full_text[line_start:min(line_start + 300, section_end)]
                text_preview = text_preview.replace('\n', ' ')[:200]

                region = Region(
                    doc_id=self.doc_id,
                    region_id=region_id,
                    section_hierarchy=list(current_hierarchy),
                    pages=pages,
                    char_range=(line_start, section_end),
                    heading_text=f"{marker}. {title}",
                    level=level,
                    text_preview=text_preview
                )
                self.regions.append(region)

    def _match_section(self, line: str) -> Optional[tuple[int, str, str]]:
        """
        Try to match line against section patterns.
        Returns (level, marker, title) or None
        """
        # Skip lines that are too long (probably not headers)
        if len(line) > 150:
            return None

        # Skip table of contents entries (contain dots or page numbers)
        if '...' in line or re.search(r'\s\d+$', line):
            return None

        # Try Roman numeral main section
        match = self.PATTERNS["roman_main"].match(line)
        if match:
            return (1, match.group(1), match.group(2))

        # Try Arabic numeral main section (only at start of document)
        match = self.PATTERNS["arabic_main"].match(line)
        if match:
            # Check if this looks like a main section (capital letter start, reasonable length)
            title = match.group(2)
            if len(title) > 3 and title[0].isupper():
                return (1, match.group(1), title)

        # Try letter subsection
        match = self.PATTERNS["letter_sub"].match(line)
        if match:
            title = match.group(2)
            # Must be reasonably short to be a header
            if len(title) < 100 and title[0].isupper():
                return (2, match.group(1), title)

        return None

    def _find_section_end(self, start_offset: int, level: int) -> int:
        """Find where this section ends (next same-or-higher level section)"""
        lines = self.full_text[start_offset:].split('\n')
        current_offset = start_offset

        # Skip first line (the header itself)
        first_line = True

        for line in lines:
            if first_line:
                first_line = False
                current_offset += len(line) + 1
                continue

            line_stripped = line.strip()
            section_info = self._match_section(line_stripped)

            if section_info:
                found_level, _, _ = section_info
                # End if we hit a section at same or higher level
                if found_level <= level:
                    return current_offset

            current_offset += len(line) + 1

        # If no next section found, return end of document
        return len(self.full_text)

    def to_json(self) -> list[dict]:
        """Convert regions to JSON-serializable format"""
        return [
            {
                "doc_id": r.doc_id,
                "region_id": r.region_id,
                "section_hierarchy": r.section_hierarchy,
                "pages": r.pages,
                "char_range": list(r.char_range),
                "heading_text": r.heading_text,
                "level": r.level,
                "text_preview": r.text_preview
            }
            for r in self.regions
        ]


def extract_regions(pdf_path: Path, doc_id: str, output_path: Optional[Path] = None) -> list[dict]:
    """
    Extract regions from a PDF and optionally save to JSON.

    Args:
        pdf_path: Path to PDF file
        doc_id: Identifier for this document
        output_path: Optional path to save JSON output

    Returns:
        List of region dictionaries
    """
    extractor = RegionExtractor(pdf_path, doc_id)
    extractor.extract()
    regions = extractor.to_json()

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(regions, f, indent=2)
        print(f"Saved {len(regions)} regions to {output_path}")

    return regions


def main():
    """Extract regions from both cybersecurity guidance documents"""
    data_dir = Path("data/raw")
    output_dir = Path("data/regions")

    docs = [
        ("cybersecurity_2014.pdf", "cybersecurity_2014"),
        ("cybersecurity_2023.pdf", "cybersecurity_2025"),  # Actually 2025 content
    ]

    for filename, doc_id in docs:
        pdf_path = data_dir / filename
        output_path = output_dir / f"{doc_id}_regions.json"

        print(f"\n{'='*60}")
        print(f"Extracting regions from: {filename}")
        print(f"{'='*60}")

        regions = extract_regions(pdf_path, doc_id, output_path)

        print(f"\nFound {len(regions)} regions:")
        for r in regions:
            indent = "  " * (r["level"] - 1)
            pages = f"p.{r['pages'][0]}" if len(r['pages']) == 1 else f"p.{r['pages'][0]}-{r['pages'][-1]}"
            print(f"{indent}[{r['region_id']}] {r['heading_text'][:50]} ({pages})")


if __name__ == "__main__":
    main()
