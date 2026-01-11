"""
Spike 4: Classification Prompt Testing
Test if LLM can consistently classify change types
"""

import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Config from .env
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "google/gemini-2.5-flash")

# OpenRouter client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# Change taxonomy
CHANGE_TAXONOMY = """
CHANGE TYPES:
- NEW_REQUIREMENT: Content that didn't exist in old version, now required in new version
- REMOVED: Content that existed in old version, now gone from new version
- STRICTER: Same topic, but requirements are now more stringent
- MORE_LENIENT: Same topic, but requirements are now less stringent
- CLARIFICATION: Same meaning, but clearer language in new version
- RESTRUCTURED: Content moved to different section, not substantively changed
- EDITORIAL: Cosmetic/formatting changes only, no regulatory impact
- EXPANDED: Same requirement, but significantly more detail added
"""

# Test cases extracted from actual documents
TEST_CASES = [
    {
        "id": 1,
        "name": "SBOM Requirements",
        "expected_type": "NEW_REQUIREMENT",
        "v1_text": "(No equivalent content in 2014 guidance)",
        "v2_text": """Software Bill of Materials (SBOM) (Section 524B(b)(3))

FDA recommends that a sponsor include an SBOM in all device submissions. An SBOM is
a list of all software components within a device, including commercial, open source,
and in-house developed software. For each software component, the SBOM identifies the
component name, version, manufacturer/author, and any known vulnerabilities.""",
    },
    {
        "id": 2,
        "name": "Scope Section",
        "expected_type": "EXPANDED",
        "v1_text": """2. Scope
This guidance provides recommendations to consider and information to include in
FDA medical device premarket submissions for effective cybersecurity management.
Effective cybersecurity management is intended to reduce the risk to patients by
decreasing the likelihood that device functionality is intentionally or unintentionally
compromised by inadequate cybersecurity.""",
        "v2_text": """II. Scope
This guidance provides recommendations regarding premarket submission content for
managing cybersecurity risks associated with medical devices. The guidance is applicable
to devices that contain software (including firmware) or programmable logic, as well as
software that is a medical device, and applies generally to devices within the scope of
this guidance, including, but not limited to, devices containing artificial intelligence (AI)
and cloud-based services. This guidance applies to premarket submissions including 510(k)s,
De Novo requests, PMAs, PDPs, BLAs, and HDE applications.""",
    },
    {
        "id": 3,
        "name": "Cybersecurity Definition Clarity",
        "expected_type": "CLARIFICATION",
        "v1_text": """Cybersecurity - is the process of preventing unauthorized access, modification,
misuse or denial of use, or the unauthorized use of information that is stored, accessed,
or transferred from a medical device to an external recipient.""",
        "v2_text": """Cybersecurity - means the process of preventing unauthorized access, modification,
misuse, or denial of use, or the unauthorized use of information that is stored, accessed,
or transferred from a medical device to an external recipient, as well as ensuring the
confidentiality, integrity, and availability of information and the device itself.""",
    },
    {
        "id": 4,
        "name": "Recognized Standards List",
        "expected_type": "REMOVED",
        "v1_text": """7. Recognized Standards
The following standards may be useful references:
1. CLSI, AUTO11-A - IT Security of In Vitro Diagnostic Instruments and Software Systems
2. IEC, TR 80001-2-2 Edition 1.0 2012-07 - Application of risk management for IT networks
3. AAMI/ANSI/IEC, TIR 80001-2-2:2012 - Application of risk management for IT networks
4. IEC, /TS 62443-1-1 Edition 1.0 2009-07 - Industrial communication networks""",
        "v2_text": "(This specific list of recognized standards is no longer included in the 2023 guidance. Standards are now referenced inline where relevant.)",
    },
    {
        "id": 5,
        "name": "Security Functions",
        "expected_type": "STRICTER",
        "v1_text": """5. Cybersecurity Functions
Manufacturers should consider the following cybersecurity functions:
- Limit access to devices through the appropriate authentication of users
- Ensure trusted content by restricting software or firmware updates
- Use fail-safe strategies to maintain device functionality""",
        "v2_text": """V. Using an SPDF to Manage Cybersecurity Risks
Manufacturers MUST implement a Secure Product Development Framework (SPDF) that includes:
- Threat modeling during design phase
- Security risk assessment throughout lifecycle
- Mandatory penetration testing before submission
- Continuous vulnerability monitoring post-market
- Documented incident response procedures""",
    },
]

CLASSIFICATION_PROMPT = """You are analyzing changes between two versions of an FDA regulatory guidance document.

{taxonomy}

Given these two passages:

VERSION 1 (older):
"{v1_text}"

VERSION 2 (newer):
"{v2_text}"

Classify this change into exactly ONE category from the list above.

Respond in JSON format only:
{{
  "change_type": "TYPE_HERE",
  "summary": "One sentence describing what changed",
  "impact": "HIGH/MEDIUM/LOW/NONE",
  "confidence": 0.0 to 1.0
}}"""


def classify_change(v1_text, v2_text):
    """Call LLM to classify a change"""
    prompt = CLASSIFICATION_PROMPT.format(
        taxonomy=CHANGE_TAXONOMY,
        v1_text=v1_text,
        v2_text=v2_text
    )

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,  # Low temp for consistency
    )

    return response.choices[0].message.content


def parse_response(response_text):
    """Parse JSON from LLM response"""
    try:
        # Try to extract JSON from response
        json_match = response_text
        if "```json" in response_text:
            json_match = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            json_match = response_text.split("```")[1].split("```")[0]

        return json.loads(json_match.strip())
    except (json.JSONDecodeError, IndexError):
        return {"error": "Failed to parse", "raw": response_text}


def main():
    print("="*60)
    print("Spike 4: Classification Prompt Testing")
    print("="*60)
    print(f"\nModel: {LLM_MODEL}")
    print(f"Testing {len(TEST_CASES)} change pairs")

    results = []

    for test in TEST_CASES:
        print(f"\n{'='*60}")
        print(f"Test {test['id']}: {test['name']}")
        print(f"Expected: {test['expected_type']}")
        print("="*60)

        # Call LLM
        raw_response = classify_change(test['v1_text'], test['v2_text'])
        parsed = parse_response(raw_response)

        print(f"\nRaw response:\n{raw_response[:500]}...")
        print(f"\nParsed: {json.dumps(parsed, indent=2)}")

        # Check correctness
        if "error" in parsed:
            correct = False
            predicted = "PARSE_ERROR"
        else:
            predicted = parsed.get("change_type", "UNKNOWN")
            correct = predicted == test['expected_type']

        status = "✓ CORRECT" if correct else "✗ INCORRECT"
        print(f"\n{status}")
        print(f"  Expected: {test['expected_type']}")
        print(f"  Got: {predicted}")

        results.append({
            "test_id": test['id'],
            "name": test['name'],
            "expected": test['expected_type'],
            "predicted": predicted,
            "correct": correct,
            "parsed": parsed
        })

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    correct_count = sum(1 for r in results if r['correct'])
    print(f"\nAccuracy: {correct_count}/{len(results)} ({100*correct_count/len(results):.0f}%)")

    print("\nResults:")
    for r in results:
        status = "✓" if r['correct'] else "✗"
        print(f"  {status} {r['name']}: expected {r['expected']}, got {r['predicted']}")

    # Check JSON consistency
    valid_json = sum(1 for r in results if "error" not in r['parsed'])
    print(f"\nJSON parsing: {valid_json}/{len(results)} valid")

    print("\n--- Conclusion ---")
    if correct_count >= 4:
        print("✓ Classification prompt works reliably")
    else:
        print("⚠ Classification prompt needs refinement")


if __name__ == "__main__":
    main()
