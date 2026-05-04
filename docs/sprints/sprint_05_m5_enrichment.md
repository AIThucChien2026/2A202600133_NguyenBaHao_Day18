# Sprint 05: M5 — Enrichment Pipeline (Bonus)

## 🎯 Mục tiêu (Plan.md)
Làm giàu nội dung cho từng chunk TRƯỚC khi đưa vào Database để tăng khả năng tìm thấy và hiểu ngữ cảnh của AI.

## 🔄 Luồng xử lý (Workflow)

```mermaid
graph LR
    C[Raw Chunk] --> CP[Contextual Prepend]
    C --> HyQA[Hypothesis Questions]
    C --> Meta[Auto Metadata Extraction]
    CP & HyQA & Meta --> EC[Enriched Chunk]
    EC --> DB[Qdrant Indexing]
```

1.  **Contextual Prepend**:
    *   Dùng LLM viết 1 câu mô tả chunk này nằm ở đâu trong tài liệu gốc.
    *   Gắn câu này vào đầu chunk.
2.  **Hypothesis Questions (HyQA)**:
    *   LLM tự đặt ra 3 câu hỏi mà chunk này có thể trả lời.
    *   Lưu các câu hỏi này cùng với chunk.
    *   *Lợi ích*: Khi người dùng hỏi tương tự, vector search sẽ bắt trúng HyQA cực nhanh.
3.  **Auto Metadata**:
    *   Tự động trích xuất Topic, Entities, Category (HR, IT, Finance) bằng LLM.

## ✅ Trạng thái
- [x] Đã chuyển đổi sang SDK `google-genai` mới nhất.
- [x] Đã implement cơ chế Retry 5 lần khi gặp lỗi Rate Limit (429).
- [x] Tích hợp thành công vào Pipeline chính.
