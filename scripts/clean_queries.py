import json

def clean_queries():
    input_path = "data/eval/chunk_queries_generated.json"
    output_path = "data/eval/chunk_queries_cleaned.json"

    with open(input_path, "r") as f:
        queries = json.load(f)

    # Indices to process (0-indexed)
    # 0: DELETE
    # 1: REWRITE
    # 2: DELETE
    # 4: REWRITE
    # 6: DELETE
    # 7: DELETE
    # 8: DELETE
    # 36: DELETE

    # We'll use a set of indices to delete to keep it efficient
    delete_indices = {0, 2, 6, 7, 8, 36}
    
    # Map of index -> new question text
    rewrites = {
        1: "What cybersecurity risk management topics are detailed in Section V.A?",
        4: "What are the requirements for the Software Bill of Materials (SBOM)?"
    }

    cleaned_queries = []
    
    for i, item in enumerate(queries):
        if i in delete_indices:
            continue
        
        if i in rewrites:
            item["question"] = rewrites[i]
            # Optional: add a flag or note? The user didn't ask for it in the final file, 
            # but for tracking it might be good. I'll strictly follow the 'cleaned' request and just change the text.
        
        cleaned_queries.append(item)

    with open(output_path, "w") as f:
        json.dump(cleaned_queries, f, indent=2)
    
    print(f"Original count: {len(queries)}")
    print(f"Cleaned count: {len(cleaned_queries)}")
    print(f"Saved to {output_path}")

if __name__ == "__main__":
    clean_queries()
