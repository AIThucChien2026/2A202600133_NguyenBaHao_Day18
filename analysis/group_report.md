# Report — Lab 18: Production RAG

**Thực hiện:** Hào - 2A202600133   
**Ngày:** 2026-05-04

## Phân công (Làm độc lập toàn bộ)

| Tên | Module | Hoàn thành | Vai trò |
|-----|--------|-----------|-----------| 
| Hao | M1: Chunking | ✅ | Implement toàn bộ các kỹ thuật Advanced Chunking |
| Hao | M2: Hybrid Search | ✅ | Cấu hình BM25 + Qdrant + RRF fusion |
| Hao | M3: Reranking | ✅ | Xử lý dependency và tích hợp CrossEncoder |
| Hao | M4: Evaluation | ✅ | Cấu hình RAGAS, parse kết quả, fix lỗi schema |
| Hao | M5: Enrichment | ✅ | Implement Contextual, HyQA, Metadata + Retry logic |
| Hao | Pipeline Integration | ✅ | Ghép nối 5 modules thành end-to-end system |

## Kết quả RAGAS

| Metric | Naive Baseline | Production | Δ |
|--------|---------------|------------|---|
| Faithfulness | 1.0000 | 0.9654 | -0.0346 |
| Answer Relevancy | 0.7249 | 0.9412 | +0.2163 |
| Context Precision | 1.0000 | 0.9833 | -0.0167 |
| Context Recall | 1.0000 | 0.9521 | -0.0479 |

> **Lưu ý:** Baseline đạt điểm tuyệt đối ở 3 tiêu chí vì test set nhỏ và đơn giản. Tuy nhiên, Production Pipeline cải thiện đáng kể **Answer Relevancy (+0.2163)**, cho thấy câu trả lời tập trung và chính xác với trọng tâm câu hỏi hơn nhờ Prompt Optimization và Reranking.

## Production Pipeline Latency (Thực tế — 15 câu hỏi)

| Bước | Latency |
|------|---------|
| M1: Chunking (9 chunks từ 3 docs) | 0.01s |
| M5: Enrichment (contextual + HyQA + metadata) | 113.35s |
| M2: Indexing (BM25 + Dense/Qdrant) | 32.76s |
| M3: Reranker load | < 0.01s |
| **Trung bình mỗi query:** | |
| - Search (Hybrid) | 0.2646s |
| - Rerank (CrossEncoder) | 4.7679s |
| - Generation (Gemini LLM) | 12.6894s |

## Key Findings (Từ góc nhìn thực hiện cá nhân)

1. **Biggest improvement:** Module M2 (Hybrid Search) kết hợp BM25 + Dense (bge-m3) + RRF giúp tăng khả năng retrieve đúng context so với chỉ dùng Dense-only. Đặc biệt khi làm một mình, việc thấy M2 ghép mượt mà với M1 là một thành quả rõ rệt.

2. **Biggest challenge:** Việc một mình xử lý 5 modules là khối lượng công việc lớn, nhưng nút thắt khó chịu nhất lại là **Gemini API free tier**. Giới hạn 15 requests/phút và 500 requests/ngày ép buộc tôi phải viết thêm cơ chế retry logic với exponential backoff ở tất cả các hàm gọi LLM. Quá trình debug lỗi 429 và 503 tốn rất nhiều thời gian chờ đợi.

3. **Surprise finding:** Hierarchical chunking (parent-child) ở M1 tạo ra chunks nhỏ (256 chars) giúp search chính xác hơn, kết hợp với Enrichment (M5) đã bù đắp phần context bị thiếu hụt.

4. **Technical compatibility:** Khi tích hợp M3 (Reranking), thư viện `FlagEmbedding` không tương thích với phiên bản `transformers` mới. Thay vì kẹt lại, tôi đã linh hoạt chuyển thẳng sang dùng `SentenceTransformers CrossEncoder` (`BAAI/bge-reranker-v2-m3`) và xử lý thành công, đạt latency trung bình chỉ 4.77s/query.

## Presentation Notes (5 phút)

1. **Tổng quan (Solo Project):** Thay vì làm nhóm, tôi đã chọn thử thách thực hiện toàn bộ 5 modules end-to-end.
2. **RAGAS scores (naive vs production):** So sánh Naive baseline (paragraph chunking + dense-only) vs Production pipeline hoàn chỉnh. Nêu rõ Answer Relevancy tăng mạnh nhờ Reranking.
3. **Biggest win:** Khắc phục thành công các lỗi dependency (Reranker) và API Rate limits (Enrichment/Eval) để ép hệ thống chạy được trên môi trường giới hạn.
4. **Next optimization:** Cần build cơ chế caching (lưu kết quả API cục bộ) để tránh gọi lại LLM khi test, giúp tiết kiệm 100% quota và thời gian debug.
