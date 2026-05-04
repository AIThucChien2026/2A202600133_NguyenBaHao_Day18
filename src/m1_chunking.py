"""
Module 1: Advanced Chunking Strategies
=======================================
Implement semantic, hierarchical, và structure-aware chunking.
So sánh với basic chunking (baseline) để thấy improvement.

Test: pytest tests/test_m1.py
"""

import os, sys, glob, re
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (DATA_DIR, HIERARCHICAL_PARENT_SIZE, HIERARCHICAL_CHILD_SIZE,
                    SEMANTIC_THRESHOLD)


@dataclass
class Chunk:
    text: str
    metadata: dict = field(default_factory=dict)
    parent_id: str | None = None


def load_documents(data_dir: str = DATA_DIR) -> list[dict]:
    """Load all markdown/text files from data/. (Đã implement sẵn)"""
    docs = []
    for fp in sorted(glob.glob(os.path.join(data_dir, "*.md"))):
        with open(fp, encoding="utf-8") as f:
            docs.append({"text": f.read(), "metadata": {"source": os.path.basename(fp)}})
    return docs


# ─── Baseline: Basic Chunking (để so sánh) ──────────────


def chunk_basic(text: str, chunk_size: int = 500, metadata: dict | None = None) -> list[Chunk]:
    """
    Basic chunking: split theo paragraph (\\n\\n).
    Đây là baseline — KHÔNG phải mục tiêu của module này.
    (Đã implement sẵn)
    """
    metadata = metadata or {}
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    current = ""
    for i, para in enumerate(paragraphs):
        if len(current) + len(para) > chunk_size and current:
            chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks)}))
            current = ""
        current += para + "\n\n"
    if current.strip():
        chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks)}))
    return chunks


# ─── Strategy 1: Semantic Chunking ───────────────────────


def chunk_semantic(text: str, threshold: float = SEMANTIC_THRESHOLD,
                   metadata: dict | None = None) -> list[Chunk]:
    """
    Split text by sentence similarity — nhóm câu cùng chủ đề.
    Tốt hơn basic vì không cắt giữa ý.

    Args:
        text: Input text.
        threshold: Cosine similarity threshold. Dưới threshold → tách chunk mới.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        List of Chunk objects grouped by semantic similarity.
    """
    metadata = metadata or {}
    # Split text into sentences
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n\n', text) if s.strip()]
    if not sentences:
        return []

    # Encode sentences
    from sentence_transformers import SentenceTransformer
    import numpy as np
    
    # Using a fast, small model for semantic chunking, load only once
    global _semantic_model
    if '_semantic_model' not in globals():
        _semantic_model = SentenceTransformer("all-MiniLM-L6-v2")
    model = _semantic_model
    embeddings = model.encode(sentences)

    def cosine_sim(a, b):
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    chunks = []
    current_group = [sentences[0]]
    
    for i in range(1, len(sentences)):
        sim = cosine_sim(embeddings[i-1], embeddings[i])
        if sim < threshold:
            # Create a chunk from the current group
            chunks.append(Chunk(
                text=" ".join(current_group),
                metadata={**metadata, "chunk_index": len(chunks), "strategy": "semantic"}
            ))
            current_group = []
        current_group.append(sentences[i])
    
    # Don't forget last group
    if current_group:
        chunks.append(Chunk(
            text=" ".join(current_group),
            metadata={**metadata, "chunk_index": len(chunks), "strategy": "semantic"}
        ))

    return chunks


# ─── Strategy 2: Hierarchical Chunking ──────────────────


def chunk_hierarchical(text: str, parent_size: int = HIERARCHICAL_PARENT_SIZE,
                       child_size: int = HIERARCHICAL_CHILD_SIZE,
                       metadata: dict | None = None) -> tuple[list[Chunk], list[Chunk]]:
    """
    Parent-child hierarchy: retrieve child (precision) → return parent (context).
    Đây là default recommendation cho production RAG.

    Args:
        text: Input text.
        parent_size: Chars per parent chunk.
        child_size: Chars per child chunk.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        (parents, children) — mỗi child có parent_id link đến parent.
    """
    metadata = metadata or {}
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    
    parents = []
    children = []
    
    current_parent_text = ""
    p_index = 0
    
    for para in paragraphs:
        if len(current_parent_text) + len(para) > parent_size and current_parent_text:
            # Finalize parent
            pid = f"parent_{p_index}"
            parent_chunk = Chunk(text=current_parent_text.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": pid})
            parents.append(parent_chunk)
            
            # Split into children
            parent_text = parent_chunk.text
            for i in range(0, len(parent_text), child_size):
                child_text = parent_text[i:i + child_size].strip()
                if child_text:
                    children.append(Chunk(text=child_text, metadata={**metadata, "chunk_type": "child"}, parent_id=pid))
            
            current_parent_text = ""
            p_index += 1
            
        current_parent_text += para + "\n\n"
        
    if current_parent_text.strip():
        pid = f"parent_{p_index}"
        parent_chunk = Chunk(text=current_parent_text.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": pid})
        parents.append(parent_chunk)
        parent_text = parent_chunk.text
        for i in range(0, len(parent_text), child_size):
            child_text = parent_text[i:i + child_size].strip()
            if child_text:
                children.append(Chunk(text=child_text, metadata={**metadata, "chunk_type": "child"}, parent_id=pid))

    return parents, children


# ─── Strategy 3: Structure-Aware Chunking ────────────────


def chunk_structure_aware(text: str, metadata: dict | None = None) -> list[Chunk]:
    """
    Parse markdown headers → chunk theo logical structure.
    Giữ nguyên tables, code blocks, lists — không cắt giữa chừng.

    Args:
        text: Markdown text.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        List of Chunk objects, mỗi chunk = 1 section (header + content).
    """
    metadata = metadata or {}
    # Split by markdown headers
    sections = re.split(r'(^#{1,3}\s+.+$)', text, flags=re.MULTILINE)
    
    chunks = []
    current_header = ""
    current_content = ""
    
    for part in sections:
        if re.match(r'^#{1,3}\s+', part):
            if current_content.strip():
                chunks.append(Chunk(
                    text=f"{current_header}\n{current_content}".strip(),
                    metadata={**metadata, "section": current_header, "strategy": "structure"}
                ))
            current_header = part.strip()
            current_content = ""
        else:
            current_content += part
            
    # Don't forget last section
    if current_header or current_content.strip():
        chunks.append(Chunk(
            text=f"{current_header}\n{current_content}".strip(),
            metadata={**metadata, "section": current_header, "strategy": "structure"}
        ))
        
    return chunks


# ─── A/B Test: Compare All Strategies ────────────────────


def compare_strategies(documents: list[dict]) -> dict:
    """
    Run all strategies on documents and compare.

    Returns:
        {"basic": {...}, "semantic": {...}, "hierarchical": {...}, "structure": {...}}
    """
    results = {}
    
    def get_stats(chunks):
        if not chunks:
            return {"count": 0, "avg": 0, "min": 0, "max": 0}
        lengths = [len(c.text) for c in chunks]
        return {
            "count": len(chunks),
            "avg": sum(lengths) / len(lengths),
            "min": min(lengths),
            "max": max(lengths)
        }

    all_texts = "\n\n".join([d["text"] for d in documents])
    
    # 1. Basic
    basic_chunks = []
    for d in documents:
        basic_chunks.extend(chunk_basic(d["text"]))
    results["basic"] = get_stats(basic_chunks)
    
    # 2. Semantic
    semantic_chunks = []
    for d in documents:
        semantic_chunks.extend(chunk_semantic(d["text"]))
    results["semantic"] = get_stats(semantic_chunks)
    
    # 3. Hierarchical
    p_chunks, c_chunks = [], []
    for d in documents:
        ps, cs = chunk_hierarchical(d["text"])
        p_chunks.extend(ps)
        c_chunks.extend(cs)
    results["hierarchical"] = {
        "parents": get_stats(p_chunks),
        "children": get_stats(c_chunks)
    }
    
    # 4. Structure
    structure_chunks = []
    for d in documents:
        structure_chunks.extend(chunk_structure_aware(d["text"]))
    results["structure"] = get_stats(structure_chunks)
    
    # Print comparison table
    print("\n" + "="*70)
    print(f"{'Strategy':<20} | {'Count':<8} | {'Avg Len':<8} | {'Min':<6} | {'Max':<6}")
    print("-"*70)
    for name, stats in results.items():
        if name == "hierarchical":
            p = stats["parents"]
            c = stats["children"]
            print(f"{'hier-parent':<20} | {p['count']:<8} | {p['avg']:<8.1f} | {p['min']:<6} | {p['max']:<6}")
            print(f"{'hier-child':<20} | {c['count']:<8} | {c['avg']:<8.1f} | {c['min']:<6} | {c['max']:<6}")
        else:
            print(f"{name:<20} | {stats['count']:<8} | {stats['avg']:<8.1f} | {stats['min']:<6} | {stats['max']:<6}")
    print("="*70)

    return results


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents")
    results = compare_strategies(docs)
    for name, stats in results.items():
        print(f"  {name}: {stats}")
