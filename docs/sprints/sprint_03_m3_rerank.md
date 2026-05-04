# Sprint 03: M3 — Reranking Strategy

## 🎯 Mục tiêu (Plan.md)
Sử dụng mô hình Cross-Encoder để chấm điểm lại Top-20 kết quả từ bước Search, nhằm chọn ra Top-3 chính xác nhất cho LLM.

## 🔄 Luồng xử lý (Workflow)

```mermaid
graph TD
    S[Hybrid Search Results - Top 20] --> R[Cross-Encoder Reranker]
    Q[User Question] --> R
    R --> Score[Calculate Relatability Score]
    Score --> Sort[Sort by Score Descending]
    Sort --> Top3[Final Top-3 Chunks]
```

1.  **Input**: Câu hỏi + danh sách 20 chunks tiềm năng từ Hybrid Search.
2.  **Cross-Encoding**:
    *   Sử dụng model `BAAI/bge-reranker-v2-m3`.
    *   Thay vì tính vector riêng lẻ, model này đọc cả (Câu hỏi, Chunk) cùng lúc để chấm điểm sự liên quan tuyệt đối.
3.  **Re-sorting**:
    *   Sắp xếp lại danh sách dựa trên điểm của Reranker.
    *   Cắt lấy Top-3 (giảm nhiễu cho LLM, tiết kiệm Token).

## ✅ Trạng thái
- [x] Đã implement `CrossEncoderReranker` với cơ chế fallback linh hoạt (FlagEmbedding hoặc SentenceTransformers).
- [x] Xóa bỏ hoàn toàn các TODO markers.
- [x] Đã có hàm benchmark latency (đo tốc độ rerank).
