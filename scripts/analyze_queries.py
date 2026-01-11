import json
import re

def analyze_queries():
    with open("data/eval/chunk_queries_generated.json", "r") as f:
        queries = json.load(f)
    
    flags = []
    
    meta_patterns = [
        (r"section title", "TOO META"),
        (r"starting with", "TOO META"),
        (r"listed as the \w+ item", "TOO META"),
        (r"Where in the document", "TOO META"),
        (r"Which specific section", "TOO META"),
        (r"corresponding section number", "TOO META"),
        (r"what is its corresponding section number", "TOO META"),
        (r"belong to\?", "TOO META"),
    ]

    for i, q in enumerate(queries):
        text = q["question"]
        flag = None
        suggestion = "KEEP"
        reason = ""

        # Check Meta
        for pat, issue in meta_patterns:
            if re.search(pat, text, re.IGNORECASE):
                flag = issue
                reason = f"Matches pattern '{pat}'"
                suggestion = "DELETE" if "section" in text.lower() else "REWRITE"
                break
        
        # Check specific weak starts
        if not flag:
            if text.lower().startswith("what is the title"):
                 flag = "TOO META"
                 suggestion = "DELETE"
            elif "chunk" in text.lower():
                 flag = "TOO META"
                 suggestion = "DELETE"

        if flag:
            flags.append({
                "index": i,
                "question": text,
                "issue": flag,
                "suggestion": suggestion,
                "reason": reason
            })

    # Output report
    print(f"Found {len(flags)} flagged queries out of {len(queries)}.")
    
    print("\n| Index | Question | Issue | Suggestion |")
    print("|---|---|---|---|")
    for item in flags:
        print(f"| {item['index']} | {item['question']} | {item['issue']} | {item['suggestion']} |")

if __name__ == "__main__":
    analyze_queries()
