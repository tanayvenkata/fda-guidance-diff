"""
Query-Region Pair Generator

Creates evaluation pairs using:
1. Query-first: Seed queries from known important topics
2. Region-first: Claude generates queries from each region
"""

import os
import json
import re
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import fitz

load_dotenv()

# Config
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "google/gemini-2.5-flash")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

DATA_DIR = Path("data")
REGIONS_DIR = DATA_DIR / "regions"
EVAL_DIR = DATA_DIR / "eval"
RAW_DIR = DATA_DIR / "raw"

# Seed queries from King & Spalding analysis (query-first approach)
SEED_QUERIES = [
    {
        "query": "What are the Software Bill of Materials (SBOM) requirements?",
        "keywords": ["SBOM", "Software Bill of Materials", "software components"],
        "notes": "NEW in 2023 - not in 2014"
    },
    {
        "query": "What is the Secure Product Development Framework (SPDF)?",
        "keywords": ["SPDF", "Secure Product Development Framework"],
        "notes": "NEW in 2023 - not in 2014"
    },
    {
        "query": "What is the scope of this cybersecurity guidance?",
        "keywords": ["scope", "applicable", "applies to"],
        "notes": "Exists in both, expanded in 2023"
    },
    {
        "query": "What are the cybersecurity documentation requirements for premarket submissions?",
        "keywords": ["documentation", "premarket", "submission"],
        "notes": "Exists in both, significantly expanded"
    },
    {
        "query": "What vulnerability and penetration testing is required?",
        "keywords": ["penetration test", "vulnerability test", "security testing"],
        "notes": "NEW/EXPANDED in 2023"
    },
    {
        "query": "What are the cybersecurity labeling requirements?",
        "keywords": ["labeling", "label", "transparency"],
        "notes": "NEW/EXPANDED in 2023"
    },
    {
        "query": "What is a cyber device under Section 524B?",
        "keywords": ["cyber device", "524B", "section 524"],
        "notes": "NEW in 2023 - regulatory definition"
    },
    {
        "query": "What recognized standards should be referenced for cybersecurity?",
        "keywords": ["standard", "IEC", "NIST", "recognized"],
        "notes": "REMOVED specific list in 2023"
    },
]


def load_regions(doc_id: str) -> list[dict]:
    """Load regions for a document"""
    path = REGIONS_DIR / f"{doc_id}_regions.json"
    with open(path) as f:
        return json.load(f)


def get_region_text(region: dict, pdf_path: Path) -> str:
    """Extract full text for a region from PDF"""
    doc = fitz.open(pdf_path)
    text = ""
    for page_num in region["pages"]:
        if page_num <= len(doc):
            text += doc[page_num - 1].get_text()
    doc.close()

    # Use char_range to get exact section if available
    start, end = region["char_range"]
    full_doc = fitz.open(pdf_path)
    full_text = "".join(page.get_text() for page in full_doc)
    full_doc.close()

    return full_text[start:end]


def search_regions_for_query(query: str, keywords: list[str], regions: list[dict], pdf_path: Path) -> list[dict]:
    """Find regions that likely answer a query based on keyword matching"""
    matching_regions = []

    for region in regions:
        text = get_region_text(region, pdf_path)
        text_lower = text.lower()

        # Check if any keywords appear
        matches = sum(1 for kw in keywords if kw.lower() in text_lower)

        if matches > 0:
            matching_regions.append({
                "region_id": region["region_id"],
                "doc_id": region["doc_id"],
                "heading": region["heading_text"],
                "pages": region["pages"],
                "keyword_matches": matches
            })

    # Sort by number of matches
    matching_regions.sort(key=lambda x: x["keyword_matches"], reverse=True)
    return matching_regions


def generate_queries_for_region(region: dict, region_text: str) -> list[str]:
    """Use LLM to generate queries that a region answers (region-first approach)"""

    # Truncate text if too long
    text_sample = region_text[:3000] if len(region_text) > 3000 else region_text

    prompt = f"""This is a section from an FDA cybersecurity guidance document:

Section: {region["heading_text"]}

Content:
\"\"\"{text_sample}\"\"\"

Generate 2 specific questions that a regulatory affairs professional would ask that this section directly answers.

Requirements:
- Questions should be specific to the content, not generic
- Questions should be what someone reviewing FDA submissions would actually ask
- Return ONLY a JSON array of strings, no other text

Example format: ["Question 1?", "Question 2?"]"""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

        content = response.choices[0].message.content

        # Parse JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        queries = json.loads(content.strip())
        return queries if isinstance(queries, list) else []

    except Exception as e:
        print(f"  Error generating queries: {e}")
        return []


def find_all_regions_for_query(query: str, all_regions: dict, pdf_paths: dict) -> list[dict]:
    """Find all regions across all docs that answer a query using LLM"""

    relevant_regions = []

    for doc_id, regions in all_regions.items():
        for region in regions:
            text = get_region_text(region, pdf_paths[doc_id])
            text_sample = text[:2000] if len(text) > 2000 else text

            prompt = f"""Does this document section answer or address the following query?

Query: "{query}"

Section ({region["heading_text"]}):
\"\"\"{text_sample}\"\"\"

Answer with ONLY "yes" or "no"."""

            try:
                response = client.chat.completions.create(
                    model=LLM_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0,
                    max_tokens=10,
                )

                answer = response.choices[0].message.content.strip().lower()

                if "yes" in answer:
                    relevant_regions.append({
                        "region_id": region["region_id"],
                        "doc_id": region["doc_id"],
                        "heading": region["heading_text"],
                        "pages": region["pages"]
                    })

            except Exception as e:
                print(f"  Error checking region: {e}")
                continue

    return relevant_regions


def main():
    print("="*60)
    print("Query-Region Pair Generator")
    print("="*60)

    # Load all regions
    regions_2014 = load_regions("cybersecurity_2014")
    regions_2025 = load_regions("cybersecurity_2025")

    all_regions = {
        "cybersecurity_2014": regions_2014,
        "cybersecurity_2025": regions_2025
    }

    pdf_paths = {
        "cybersecurity_2014": RAW_DIR / "cybersecurity_2014.pdf",
        "cybersecurity_2025": RAW_DIR / "cybersecurity_2023.pdf",  # File is named 2023
    }

    query_region_pairs = []

    # Step 1: Query-first with seed queries
    print(f"\n--- Step 1: Processing {len(SEED_QUERIES)} seed queries (query-first) ---")

    for seed in SEED_QUERIES:
        print(f"\nQuery: {seed['query'][:50]}...")

        # Search both docs
        matches_2014 = search_regions_for_query(
            seed["query"],
            seed["keywords"],
            regions_2014,
            pdf_paths["cybersecurity_2014"]
        )

        matches_2025 = search_regions_for_query(
            seed["query"],
            seed["keywords"],
            regions_2025,
            pdf_paths["cybersecurity_2025"]
        )

        relevant_regions = []

        # Take top matches from each doc
        for m in matches_2014[:2]:
            relevant_regions.append({
                "region_id": m["region_id"],
                "doc_id": m["doc_id"],
                "heading": m["heading"],
                "pages": m["pages"]
            })

        for m in matches_2025[:2]:
            relevant_regions.append({
                "region_id": m["region_id"],
                "doc_id": m["doc_id"],
                "heading": m["heading"],
                "pages": m["pages"]
            })

        print(f"  Found {len(matches_2014)} regions in 2014, {len(matches_2025)} in 2025")

        query_region_pairs.append({
            "query": seed["query"],
            "relevant_regions": relevant_regions,
            "source": "seed_query",
            "notes": seed["notes"]
        })

    # Step 2: Region-first - generate queries from regions
    print(f"\n--- Step 2: Generating queries from regions (region-first) ---")

    # Sample regions from each doc (not all, to save API calls)
    sample_regions = []

    # Take main sections (level 1) from each doc
    for region in regions_2014:
        if region["level"] == 1:
            sample_regions.append(("cybersecurity_2014", region))

    for region in regions_2025:
        if region["level"] == 1:
            sample_regions.append(("cybersecurity_2025", region))

    print(f"  Processing {len(sample_regions)} main sections...")

    generated_queries = set()  # Avoid duplicates

    for doc_id, region in sample_regions:
        print(f"\n  Region: {region['heading_text'][:40]}...")

        # Get region text
        text = get_region_text(region, pdf_paths[doc_id])

        # Generate queries
        queries = generate_queries_for_region(region, text)

        for query in queries:
            if query in generated_queries:
                continue
            generated_queries.add(query)

            print(f"    Generated: {query[:50]}...")

            # Find all regions that answer this query (simplified: keyword search)
            # Using keyword extraction from the query
            keywords = [w for w in query.split() if len(w) > 4 and w.lower() not in
                       ["what", "which", "where", "when", "does", "should", "would", "could"]]

            matches_2014 = search_regions_for_query(query, keywords, regions_2014, pdf_paths["cybersecurity_2014"])
            matches_2025 = search_regions_for_query(query, keywords, regions_2025, pdf_paths["cybersecurity_2025"])

            relevant_regions = []
            for m in matches_2014[:2]:
                relevant_regions.append({
                    "region_id": m["region_id"],
                    "doc_id": m["doc_id"],
                    "heading": m["heading"],
                    "pages": m["pages"]
                })
            for m in matches_2025[:2]:
                relevant_regions.append({
                    "region_id": m["region_id"],
                    "doc_id": m["doc_id"],
                    "heading": m["heading"],
                    "pages": m["pages"]
                })

            if relevant_regions:
                query_region_pairs.append({
                    "query": query,
                    "relevant_regions": relevant_regions,
                    "source": "region_generated",
                    "source_region": region["region_id"]
                })

    # Save results
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    output_path = EVAL_DIR / "query_region_pairs.json"

    with open(output_path, 'w') as f:
        json.dump(query_region_pairs, f, indent=2)

    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total query-region pairs: {len(query_region_pairs)}")
    print(f"  - Seed queries: {len(SEED_QUERIES)}")
    print(f"  - Generated queries: {len(query_region_pairs) - len(SEED_QUERIES)}")
    print(f"\nSaved to: {output_path}")

    # Show sample
    print(f"\n--- Sample pairs ---")
    for pair in query_region_pairs[:3]:
        print(f"\nQuery: {pair['query'][:60]}...")
        print(f"  Regions: {[r['region_id'] for r in pair['relevant_regions']]}")


if __name__ == "__main__":
    main()
