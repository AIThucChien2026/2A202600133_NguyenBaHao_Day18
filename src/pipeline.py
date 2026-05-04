"""Production RAG Pipeline — Bài tập NHÓM: ghép M1+M2+M3+M4."""

import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.m1_chunking import load_documents, chunk_hierarchical
from src.m2_search import HybridSearch
from src.m3_rerank import CrossEncoderReranker
from src.m4_eval import load_test_set, evaluate_ragas, failure_analysis, save_report
from src.m5_enrichment import enrich_chunks
from config import RERANK_TOP_K


def build_pipeline():
    """Build production RAG pipeline."""
    print("=" * 60)
    print("PRODUCTION RAG PIPELINE")
    print("=" * 60)

    # Step 1: Load & Chunk (M1)
    start_m1 = time.time()
    print("\n[1/4] Chunking documents...")
    docs = load_documents()
    all_chunks = []
    for doc in docs:
        parents, children = chunk_hierarchical(doc["text"], metadata=doc["metadata"])
        for child in children:
            all_chunks.append({"text": child.text, "metadata": {**child.metadata, "parent_id": child.parent_id}})
    print(f"  {len(all_chunks)} chunks from {len(docs)} documents")
    print(f"  Latency M1: {time.time() - start_m1:.2f}s")

    # Step 2: Enrichment (M5)
    start_m5 = time.time()
    print("\n[2/4] Enriching chunks (M5)...")
    enriched = enrich_chunks(all_chunks, methods=["contextual", "hyqa", "metadata"])
    if enriched:
        # Use enriched text for indexing
        all_chunks = [{"text": e.enriched_text, "metadata": e.auto_metadata} for e in enriched]
        print(f"  Enriched {len(enriched)} chunks")
    else:
        print("  ⚠️  M5 not implemented — using raw chunks (fallback)")
    print(f"  Latency M5: {time.time() - start_m5:.2f}s")

    # Step 3: Index (M2)
    start_m2 = time.time()
    print("\n[3/4] Indexing (BM25 + Dense)...")
    search = HybridSearch()
    search.index(all_chunks)
    print(f"  Latency M2: {time.time() - start_m2:.2f}s")

    # Step 4: Reranker (M3)
    start_m3 = time.time()
    print("\n[4/4] Loading reranker...")
    reranker = CrossEncoderReranker()
    print(f"  Latency M3: {time.time() - start_m3:.2f}s")

    return search, reranker


def run_query(query: str, search: HybridSearch, reranker: CrossEncoderReranker) -> dict:
    """Run single query through pipeline with latency tracking."""
    latency = {}
    
    # Step 1: Search
    start = time.time()
    results = search.search(query)
    latency["search"] = time.time() - start
    
    # Step 2: Rerank
    start = time.time()
    docs = [{"text": r.text, "score": r.score, "metadata": r.metadata} for r in results]
    reranked = reranker.rerank(query, docs, top_k=RERANK_TOP_K)
    latency["rerank"] = time.time() - start
    
    contexts = [r.text for r in reranked] if reranked else [r.text for r in results[:3]]

    # Step 3: LLM generation
    start = time.time()
    from config import GEMINI_API_KEY, MODEL_LLM
    if GEMINI_API_KEY:
        import time as _time
        answer = None
        for _attempt in range(5):
            try:
                from google import genai
                client = genai.Client(api_key=GEMINI_API_KEY)
                context_str = "\n\n".join(contexts)
                prompt = f"Bạn là trợ lý AI hữu ích. Hãy trả lời câu hỏi dựa trên các nguồn tài liệu được cung cấp bên dưới. Nếu không có thông tin, hãy nói bạn không biết.\n\nContext:\n{context_str}\n\nQuestion: {query}"
                resp = client.models.generate_content(model=MODEL_LLM, contents=prompt)
                answer = resp.text.strip()
                break
            except Exception as e:
                err_str = str(e)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    wait = 30 + 15 * _attempt
                    print(f"  ⏳ Rate limited, waiting {wait}s (attempt {_attempt+1}/5)...")
                    _time.sleep(wait)
                else:
                    print(f"  ⚠️  Gemini generation error: {e}")
                    break
        if answer is None:
            answer = contexts[0] if contexts else "Không tìm thấy thông tin."
    else:
        answer = contexts[0] if contexts else "Không tìm thấy thông tin."
    latency["generation"] = time.time() - start
    
    return {
        "answer": answer,
        "contexts": contexts,
        "latency": latency
    }


def evaluate_pipeline(search: HybridSearch, reranker: CrossEncoderReranker):
    """Run evaluation on test set."""
    print("\n[Eval] Running queries...")
    test_set = load_test_set()
    questions, answers, all_contexts, ground_truths = [], [], [], []

    total_latency = {"search": 0.0, "rerank": 0.0, "generation": 0.0}
    for i, item in enumerate(test_set):
        res = run_query(item["question"], search, reranker)
        answer = res["answer"]
        contexts = res["contexts"]
        
        for k in total_latency:
            total_latency[k] += res["latency"].get(k, 0)
            
        questions.append(item["question"])
        answers.append(answer)
        all_contexts.append(contexts)
        ground_truths.append(item["ground_truth"])
        print(f"  [{i+1}/{len(test_set)}] {item['question'][:50]}...")

    print("\n[Eval] Average Latency per query:")
    for k, v in total_latency.items():
        print(f"  - {k:<10}: {v/len(test_set):.4f}s")

    print("\n[Eval] Running RAGAS...")
    results = evaluate_ragas(questions, answers, all_contexts, ground_truths)

    print("\n" + "=" * 60)
    print("PRODUCTION RAG SCORES")
    print("=" * 60)
    for m in ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]:
        s = results.get(m, 0)
        print(f"  {'✓' if s >= 0.75 else '✗'} {m}: {s:.4f}")

    failures = failure_analysis(results.get("per_question", []))
    save_report(results, failures)
    return results


if __name__ == "__main__":
    start = time.time()
    search, reranker = build_pipeline()
    evaluate_pipeline(search, reranker)
    print(f"\nTotal: {time.time() - start:.1f}s")
