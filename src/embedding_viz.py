"""
Embedding Visualization - Sanity Check

Uses UMAP to reduce embeddings to 2D and visualize clustering.
Checks if semantically similar chunks cluster together.
"""

import os
import sys
from pathlib import Path
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import matplotlib.pyplot as plt

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from chunking_strategies import FDAChunker

load_dotenv()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5")


def main():
    print("=" * 60)
    print("Embedding Visualization - Sanity Check")
    print("=" * 60)

    # Load and chunk both documents
    docs = [
        ("data/raw/cybersecurity_2014.pdf", "2014", "2014"),
        ("data/raw/cybersecurity_2023.pdf", "2025", "2025"),
    ]

    all_chunks = []
    for pdf_path, doc_id, version in docs:
        print(f"\nChunking {doc_id}...")
        chunker = FDAChunker(Path(pdf_path), f"cyber_{doc_id}", version)
        chunks = chunker.chunk_parent_child()
        all_chunks.extend(chunks)
        print(f"  -> {len(chunks)} chunks")

    print(f"\nTotal chunks: {len(all_chunks)}")

    # Embed all chunks
    print(f"\nLoading embedding model: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)

    print("Embedding chunks...")
    texts = [c.text for c in all_chunks]
    embeddings = model.encode(texts, show_progress_bar=True)
    embeddings = np.array(embeddings)
    print(f"  -> Embeddings shape: {embeddings.shape}")

    # UMAP reduction
    print("\nRunning UMAP dimensionality reduction...")
    try:
        from umap import UMAP
    except ImportError:
        print("Installing umap-learn...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "umap-learn"])
        from umap import UMAP

    reducer = UMAP(n_components=2, random_state=42, n_neighbors=15, min_dist=0.1)
    reduced = reducer.fit_transform(embeddings)
    print(f"  -> Reduced shape: {reduced.shape}")

    # Create figure with two plots
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    # Plot 1: Color by document (colorblind-friendly: blue/orange/purple)
    ax1 = axes[0]
    versions = [c.doc_version for c in all_chunks]
    # Using colorblind-friendly palette: blue/orange
    version_colors = ['#0077BB' if v == '2014' else '#EE7733' for v in versions]

    ax1.scatter(reduced[:, 0], reduced[:, 1], c=version_colors, alpha=0.7, s=60)
    ax1.set_title('Chunks by Document Version', fontsize=14, fontweight='bold')
    ax1.set_xlabel('UMAP 1')
    ax1.set_ylabel('UMAP 2')

    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#0077BB', label='2014 (old)'),
        Patch(facecolor='#EE7733', label='2025 (new)'),
    ]
    ax1.legend(handles=legend_elements, loc='upper right')

    # Plot 2: Color by section topic (parent heading)
    ax2 = axes[1]

    # Extract main topic from section hierarchy
    def get_topic(chunk):
        if chunk.section_hierarchy:
            # Get first part of heading (e.g., "II. Scope" -> "Scope")
            heading = chunk.section_hierarchy[0]
            # Remove number prefix
            import re
            match = re.match(r'^[IVX]+\.\s*(.+)$|^\d+\.\s*(.+)$', heading)
            if match:
                return match.group(1) or match.group(2)
            return heading[:30]
        return "Unknown"

    topics = [get_topic(c) for c in all_chunks]
    unique_topics = list(set(topics))

    # Assign colors (using colorblind-friendly colormap)
    import matplotlib
    cmap = matplotlib.colormaps.get_cmap('tab20')
    topic_to_idx = {t: i for i, t in enumerate(unique_topics)}
    topic_colors = [topic_to_idx[t] for t in topics]

    scatter = ax2.scatter(reduced[:, 0], reduced[:, 1], c=topic_colors, cmap='Paired', alpha=0.7, s=60)
    ax2.set_title('Chunks by Section Topic', fontsize=14, fontweight='bold')
    ax2.set_xlabel('UMAP 1')
    ax2.set_ylabel('UMAP 2')

    # Add topic labels on the plot
    for topic in unique_topics:
        # Find centroid of this topic's points
        mask = [t == topic for t in topics]
        if any(mask):
            centroid_x = np.mean(reduced[mask, 0])
            centroid_y = np.mean(reduced[mask, 1])
            # Truncate long topic names
            label = topic[:20] + "..." if len(topic) > 20 else topic
            ax2.annotate(label, (centroid_x, centroid_y), fontsize=8,
                        ha='center', va='center',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))

    plt.tight_layout()

    # Save figure
    output_path = Path("data/output/embedding_viz.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\nVisualization saved to: {output_path}")
    plt.close()  # Close instead of show to avoid blocking

    # Print some stats
    print("\n" + "=" * 60)
    print("INTERPRETATION")
    print("=" * 60)
    print("""
Left plot (by version):
  - If 2014 and 2025 chunks are MIXED: Good! Similar topics cluster together
    regardless of which document they came from.
  - If cleanly SEPARATED: The model sees the docs as fundamentally different
    (could mean different language/style, or genuinely different content)

Right plot (by topic):
  - Topics should form distinct clusters
  - If same topic from different versions cluster together: Excellent!
    The embedding model captures semantic similarity across versions.
""")


if __name__ == "__main__":
    main()
