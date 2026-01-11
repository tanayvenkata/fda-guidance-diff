import json
import os

# Define paths
DATA_DIR = "data/eval"
INPUT_FILE = os.path.join(DATA_DIR, "query_region_pairs.json")
OUTPUT_FILE = os.path.join(DATA_DIR, "query_region_pairs.json")

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)

    print(f"Loaded {len(data)} pairs.")

    new_data = []
    
    # 1. Fix Existing Mappings
    for item in data:
        query = item.get("query", "").strip()
        
        # Q1: SBOM requirements
        if query == "What are the Software Bill of Materials (SBOM) requirements?":
            # Ensure 2025_sec12 is present and prioritized, keep sec4 if relevant (context says keep both)
            # Check if sec12 is there
            regions = item.get("relevant_regions", [])
            has_sec12 = any(r["region_id"] == "cybersecurity_2025_sec12" for r in regions)
            if not has_sec12:
                # Add it (constructing minimal region object, ideally we'd have full details but for eval ID is key)
                # We can grab details from a reference if needed, but the eval likely uses ID.
                # However, the file has full region objects. I should try to preserve them.
                # Since I don't have the region DB loaded, I'll manually construct it based on what I saw in file view
                new_region = {
                    "region_id": "cybersecurity_2025_sec12",
                    "doc_id": "cybersecurity_2025",
                    "heading": "3. Software Bill of Materials (SBOM) (Section 524B(b)(3))",
                    "pages": [39]
                }
                regions.append(new_region)
            item["relevant_regions"] = regions
            item["notes"] = "Fixed: Ensured sec12 is present"

        # Q2: SPDF
        elif query == "What is the Secure Product Development Framework (SPDF)?":
            # Add 2025_sec4
            regions = item.get("relevant_regions", [])
            has_sec4 = any(r["region_id"] == "cybersecurity_2025_sec4" for r in regions)
            if not has_sec4:
                new_region = {
                    "region_id": "cybersecurity_2025_sec4",
                    "doc_id": "cybersecurity_2025",
                    "heading": "V. Using an SPDF to Manage Cybersecurity Risks",
                    "pages": [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
                }
                regions.append(new_region)
            item["relevant_regions"] = regions
            item["notes"] = "Fixed: Added sec4 (main SPDF section)"

        # Q8: Standards
        elif query == "What recognized standards should be referenced for cybersecurity?":
            # Remove 2025_sec15 and 2025_sec16
            regions = item.get("relevant_regions", [])
            original_len = len(regions)
            regions = [r for r in regions if r["region_id"] not in ["cybersecurity_2025_sec15", "cybersecurity_2025_sec16"]]
            if len(regions) < original_len:
                 item["notes"] = "Fixed: Removed irrelevant sections (sec15, sec16)"
            item["relevant_regions"] = regions

        # Mark as reviewed
        item["reviewed"] = True
        new_data.append(item)

    # 2. Add New High-Quality Queries
    new_queries = [
        {
            "query": "What should be included in the hazard analysis for cybersecurity?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2014_sec7",
                    "doc_id": "cybersecurity_2014",
                    "heading": "1. Hazard analysis, mitigations, and design considerations pertaining to intentional and",
                    "pages": [8]
                }
            ],
            "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "What is the purpose of the cybersecurity traceability matrix?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2014_sec8",
                    "doc_id": "cybersecurity_2014",
                    "heading": "2. A traceability matrix that links your actual cybersecurity controls to the",
                    "pages": [8]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "How can manufacturers convey cybersecurity transparency to users?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2025_sec5",
                    "doc_id": "cybersecurity_2025",
                    "heading": "VI. Cybersecurity Transparency",
                    "pages": [31, 32, 33, 34]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "What are the requirements for monitoring and identifying cybersecurity vulnerabilities post-market?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2025_sec10",
                    "doc_id": "cybersecurity_2025",
                    "heading": "1. Plans and Procedures (Section 524B(b)(1))",
                    "pages": [36, 37, 38]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "What are the requirements for designing and developing processes to assure cybersecurity?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2025_sec11",
                    "doc_id": "cybersecurity_2025",
                    "heading": "2. Design, Develop, and Maintain Processes and",
                    "pages": [38, 39]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "What types of changes to a device might require a new premarket submission due to cybersecurity impact?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2025_sec14",
                    "doc_id": "cybersecurity_2025",
                    "heading": "1. Changes That May Impact Cybersecurity",
                    "pages": [39]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        },
        {
            "query": "How does the guidance apply to legacy devices?",
            "relevant_regions": [
                {
                    "region_id": "cybersecurity_2025_sec1",
                    "doc_id": "cybersecurity_2025",
                    "heading": "II. Scope",
                    "pages": [6, 7]
                }
            ],
             "source": "manual_review",
            "notes": "Added during 2025-01-10 review",
            "reviewed": True
        }
    ]

    # Check for duplicates before adding
    existing_queries = {item["query"] for item in new_data}
    for item in new_queries:
        if item["query"] not in existing_queries:
            new_data.append(item)
            print(f"Added new query: {item['query']}")
        else:
            print(f"Skipping duplicate query: {item['query']}")

    # Save
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(new_data, f, indent=2)
    
    print(f"Successfully processed {len(new_data)} items and saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
