"""
Spike 2: Embedding Similarity Testing
Can embeddings find "same topic" content across restructured documents?
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv
import fitz  # pymupdf
import numpy as np
from sentence_transformers import SentenceTransformer

# Load config
load_dotenv()
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-base-en-v1.5")

DATA_DIR = Path("data/raw")
PDF_2014 = DATA_DIR / "cybersecurity_2014.pdf"
PDF_2023 = DATA_DIR / "cybersecurity_2023.pdf"


def extract_text(pdf_path):
    """Extract full text from PDF using pymupdf"""
    doc = fitz.open(pdf_path)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def chunk_by_section(text, doc_name):
    """
    Simple chunking by section headers.
    Handles both Arabic (1. 2. 3.) and Roman (I. II. III.) numeral styles.
    """
    chunks = []

    # Split by section headers - both styles
    # Arabic: "1. Introduction" or "2. Scope"
    # Roman: "I. Introduction" or "II. Scope"
    section_pattern = r'\n(?=(?:\d+\.|[IVX]+\.)\s+[A-Z])'

    sections = re.split(section_pattern, text)

    for i, section in enumerate(sections):
        section = section.strip()
        if len(section) < 100:  # Skip very short sections (likely headers/footers)
            continue

        # Try to extract section title
        first_line = section.split('\n')[0][:100]

        chunks.append({
            "doc": doc_name,
            "chunk_id": i,
            "title": first_line,
            "text": section[:2000],  # Limit chunk size for embedding
            "full_length": len(section)
        })

    return chunks


def compute_similarity(embedding1, embedding2):
    """Compute cosine similarity between two embeddings"""
    return np.dot(embedding1, embedding2) / (np.linalg.norm(embedding1) * np.linalg.norm(embedding2))


def find_top_matches(query_embedding, target_embeddings, target_chunks, top_k=3):
    """Find top-k most similar chunks"""
    similarities = [
        compute_similarity(query_embedding, target_emb)
        for target_emb in target_embeddings
    ]

    top_indices = np.argsort(similarities)[-top_k:][::-1]

    return [
        {
            "chunk": target_chunks[idx],
            "similarity": similarities[idx]
        }
        for idx in top_indices
    ]


def main():
    print("="*60)
    print("Spike 2: Embedding Similarity Testing")
    print("="*60)

    # Load embedding model
    print(f"\nLoading embedding model: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)

    # Extract and chunk both documents
    print("\nExtracting and chunking documents...")

    text_2014 = extract_text(PDF_2014)
    text_2023 = extract_text(PDF_2023)

    chunks_2014 = chunk_by_section(text_2014, "2014")
    chunks_2023 = chunk_by_section(text_2023, "2023")

    print(f"2014 document: {len(chunks_2014)} chunks")
    print(f"2023 document: {len(chunks_2023)} chunks")

    # Show chunk titles
    print("\n--- 2014 Chunks ---")
    for c in chunks_2014:
        print(f"  [{c['chunk_id']}] {c['title'][:60]}...")

    print("\n--- 2023 Chunks ---")
    for c in chunks_2023[:10]:  # Just first 10
        print(f"  [{c['chunk_id']}] {c['title'][:60]}...")
    if len(chunks_2023) > 10:
        print(f"  ... and {len(chunks_2023) - 10} more")

    # Embed all chunks
    print("\nEmbedding chunks...")
    embeddings_2014 = model.encode([c["text"] for c in chunks_2014])
    embeddings_2023 = model.encode([c["text"] for c in chunks_2023])

    # For each 2014 chunk, find best matches in 2023
    print("\n" + "="*60)
    print("SIMILARITY RESULTS: 2014 chunks → 2023 matches")
    print("="*60)

    for i, chunk_2014 in enumerate(chunks_2014):
        matches = find_top_matches(
            embeddings_2014[i],
            embeddings_2023,
            chunks_2023,
            top_k=3
        )

        print(f"\n[2014 Chunk {chunk_2014['chunk_id']}] {chunk_2014['title'][:50]}...")
        for j, match in enumerate(matches):
            sim = match["similarity"]
            title = match["chunk"]["title"][:50]
            print(f"  Match {j+1}: {sim:.3f} | {title}...")

    # Summary statistics
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    # Calculate best match similarity for each 2014 chunk
    best_similarities = []
    for i, chunk_2014 in enumerate(chunks_2014):
        matches = find_top_matches(embeddings_2014[i], embeddings_2023, chunks_2023, top_k=1)
        best_similarities.append(matches[0]["similarity"])

    print(f"\nBest match similarities for 2014 chunks:")
    print(f"  Mean: {np.mean(best_similarities):.3f}")
    print(f"  Min:  {np.min(best_similarities):.3f}")
    print(f"  Max:  {np.max(best_similarities):.3f}")

    # Interpret results
    print("\n--- Interpretation ---")
    high_sim = sum(1 for s in best_similarities if s > 0.75)
    med_sim = sum(1 for s in best_similarities if 0.5 <= s <= 0.75)
    low_sim = sum(1 for s in best_similarities if s < 0.5)

    print(f"High similarity (>0.75): {high_sim}/{len(best_similarities)} chunks")
    print(f"Medium similarity (0.5-0.75): {med_sim}/{len(best_similarities)} chunks")
    print(f"Low similarity (<0.5): {low_sim}/{len(best_similarities)} chunks")

    if high_sim > len(best_similarities) * 0.5:
        print("\n✓ Embeddings CAN find related content across versions")
    else:
        print("\n⚠ Embeddings may struggle - consider different chunking or model")


if __name__ == "__main__":
    main()
