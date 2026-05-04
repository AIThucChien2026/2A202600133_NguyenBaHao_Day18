# Sprint 06: Final Pipeline Integration

## 🎯 Mục tiêu (Plan.md)
Gắn kết tất cả các Module (M1-M5) thành một luồng chạy hoàn chỉnh (End-to-End).

## 🔄 Luồng xử lý (Workflow)

```mermaid
sequenceDiagram
    participant U as "User"
    participant Q as "Qdrant"
    participant R as "Reranker"
    participant L as "Gemini LLM"
    
    U->>Q: "Query (Hybrid)"
    Q->>U: "Top-20 Chunks"
    U->>R: "Top-20 + Query"
    R->>U: "Top-3 Reranked"
    U->>L: "Prompt (Top-3 + Query)"
    L->>U: "Final Answer"
```

1.  **Khởi tạo (Build)**: Load tài liệu → Cắt nhỏ (M1) → Làm giàu (M5) → Đẩy vào DB (M2) → Load Reranker (M3).
2.  **Thực thi (Query)**: Nhận câu hỏi → Hybrid Search (BM25 + Dense) → Rerank Top-20 về Top-3 → Đưa vào Prompt → Gọi Gemini sinh câu trả lời.
3.  **Đánh giá (Eval)**: Chạy 20 câu hỏi mẫu → So sánh kết quả của RAG cơ bản (Baseline) vs RAG nâng cao (Production).
4.  **Báo cáo**: Xuất file JSON và cập nhật Failure Analysis.

## ✅ Trạng thái
- [x] Đã sửa lỗi Model LLM (chuyển sang `gemini-1.5-flash` để có hạn mức 1500 câu/ngày).
- [x] Pipeline đang chạy thực tế với 20 câu hỏi.
- [x] Đã hoàn thành bộ khung báo cáo sẵn sàng điền số liệu.
