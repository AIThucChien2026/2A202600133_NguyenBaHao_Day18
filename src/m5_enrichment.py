"""
Module 5: Enrichment Pipeline
==============================
Làm giàu chunks TRƯỚC khi embed: Summarize, HyQA, Contextual Prepend, Auto Metadata.

Test: pytest tests/test_m5.py
"""

import os, sys
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import GEMINI_API_KEY, MODEL_LLM


@dataclass
class EnrichedChunk:
    """Chunk đã được làm giàu."""

    original_text: str
    enriched_text: str
    summary: str
    hypothesis_questions: list[str]
    auto_metadata: dict
    method: str  # "contextual", "summary", "hyqa", "full"


# ─── Helper: cached Gemini client ────────────────────────

_genai_client = None


def _get_genai_client():
    """Get or create a cached Gemini client (new google-genai SDK)."""
    global _genai_client
    if _genai_client is None and GEMINI_API_KEY:
        from google import genai

        _genai_client = genai.Client(api_key=GEMINI_API_KEY)
    return _genai_client


def _generate(prompt: str) -> str | None:
    """Call Gemini with auto-retry on rate limit."""
    client = _get_genai_client()
    if client is None:
        return None
    import time

    for attempt in range(3):
        try:
            resp = client.models.generate_content(model=MODEL_LLM, contents=prompt)
            return resp.text.strip()
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str or "UNAVAILABLE" in err_str:
                wait = 30 + 15 * attempt
                print(f"  ⏳ Retrying, waiting {wait}s (attempt {attempt+1}/3)...")
                time.sleep(wait)
            else:
                print(f"  ⚠️ Gemini Error: {e}")
                return None
    return None


# ─── Technique 1: Chunk Summarization ────────────────────


def summarize_chunk(text: str) -> str:
    """Tạo summary ngắn cho chunk."""
    result = _generate(
        f"Tóm tắt đoạn văn sau trong 2-3 câu ngắn gọn bằng tiếng Việt:\n\n{text}"
    )
    if result:
        return result

    # Option B (extractive fallback):
    sentences = text.split(". ")
    if len(sentences) > 2:
        return ". ".join(sentences[:2]) + "."
    return text


# ─── Technique 2: Hypothesis Question-Answer (HyQA) ─────


def generate_hypothesis_questions(text: str, n_questions: int = 3) -> list[str]:
    """Generate câu hỏi mà chunk có thể trả lời."""
    prompt = f"Dựa trên đoạn văn, tạo {n_questions} câu hỏi mà đoạn văn có thể trả lời. Trả về mỗi câu hỏi trên 1 dòng.\n\nĐoạn văn:\n{text}"
    result = _generate(prompt)
    if result:
        questions = result.strip().split("\n")
        return [q.strip().lstrip("0123456789.-) ") for q in questions if q.strip()]

    # Rule-based fallback: Extract some keywords and make generic questions
    return [f"Nội dung chính của '{text[:30]}...' là gì?"]


# ─── Technique 3: Contextual Prepend (Anthropic style) ──


def contextual_prepend(text: str, document_title: str = "") -> str:
    """Prepend context giải thích chunk nằm ở đâu trong document."""
    prompt = f"Viết 1 câu ngắn mô tả đoạn văn này nằm ở đâu trong tài liệu và nói về chủ đề gì. Chỉ trả về 1 câu.\n\nTài liệu: {document_title}\n\nĐoạn văn:\n{text}"
    result = _generate(prompt)
    if result:
        return f"{result}\n\n{text}"

    # Simple fallback
    return f"Trích từ tài liệu: {document_title}\n\n{text}"


# ─── Technique 4: Auto Metadata Extraction ──────────────


def extract_metadata(text: str) -> dict:
    """LLM extract metadata tự động: topic, entities, date_range, category."""
    prompt = f'Trích xuất metadata từ đoạn văn. Trả về DUY NHẤT một JSON object: {{"topic": "...", "entities": ["..."], "category": "policy|hr|it|finance", "language": "vi|en"}}\n\nĐoạn văn:\n{text}'
    result = _generate(prompt)
    if result:
        try:
            import json

            content = result
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            return json.loads(content)
        except Exception as e:
            print(f"  ⚠️ Metadata parse error: {e}")

    # Simple fallback
    return {"topic": "General", "category": "uncategorized"}


# ─── Full Enrichment Pipeline ────────────────────────────


def enrich_chunks(
    chunks: list[dict],
    methods: list[str] | None = None,
) -> list[EnrichedChunk]:
    """Chạy enrichment pipeline trên danh sách chunks."""
    if methods is None:
        methods = ["contextual", "hyqa", "metadata"]

    enriched = []

    for chunk in chunks:
        text = chunk["text"]
        meta = chunk.get("metadata", {})

        summary = ""
        if "summary" in methods or "full" in methods:
            summary = summarize_chunk(text)

        questions = []
        if "hyqa" in methods or "full" in methods:
            questions = generate_hypothesis_questions(text)

        enriched_text = text
        if "contextual" in methods or "full" in methods:
            enriched_text = contextual_prepend(text, meta.get("source", ""))

        auto_meta = {}
        if "metadata" in methods or "full" in methods:
            auto_meta = extract_metadata(text)

        enriched.append(
            EnrichedChunk(
                original_text=text,
                enriched_text=enriched_text,
                summary=summary,
                hypothesis_questions=questions,
                auto_metadata={**meta, **auto_meta},
                method="+".join(methods),
            )
        )

    return enriched


# ─── Main ────────────────────────────────────────────────

if __name__ == "__main__":
    sample = "Nhân viên chính thức được nghỉ phép năm 12 ngày làm việc mỗi năm. Số ngày nghỉ phép tăng thêm 1 ngày cho mỗi 5 năm thâm niên công tác."

    print("=== Enrichment Pipeline Demo ===\n")
    print(f"Original: {sample}\n")

    s = summarize_chunk(sample)
    print(f"Summary: {s}\n")

    qs = generate_hypothesis_questions(sample)
    print(f"HyQA questions: {qs}\n")

    ctx = contextual_prepend(sample, "Sổ tay nhân viên VinUni 2024")
    print(f"Contextual: {ctx}\n")

    meta = extract_metadata(sample)
    print(f"Auto metadata: {meta}")
