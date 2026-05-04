# Sprint 04: M4 — RAGAS Evaluation & Analysis

## 🎯 Mục tiêu (Plan.md)
Đánh giá chất lượng hệ thống bằng các chỉ số khách quan và phân tích nguyên nhân lỗi (Failure Analysis).

## 🔄 Luồng xử lý (Workflow)

```mermaid
graph TD
    R[RAG Output] --> Eval{RAGAS Evaluator}
    Eval --> F[Faithfulness: Ans vs Context]
    Eval --> AR[Answer Relevancy: Ans vs Q]
    Eval --> CP[Context Precision: Context vs Q]
    Eval --> CR[Context Recall: Context vs GT]
    F & AR & CP & CR --> Report[Generate ragas_report.json]
    Report --> Fail[Failure Analysis for Low Scores]
```

1.  **RAGAS Metrics**:
    *   **Faithfulness**: Câu trả lời có đúng với ngữ cảnh không? (Chống ảo giác).
    *   **Answer Relevancy**: Câu trả lời có đúng trọng tâm câu hỏi không?
    *   **Context Precision**: Các chunks lấy về có sát với câu hỏi không?
    *   **Context Recall**: Chunks có chứa đủ thông tin để trả lời không?
2.  **Failure Analysis**:
    *   Tự động lọc ra 5 câu hỏi có điểm số thấp nhất.
    *   Phân loại lỗi dựa trên "Diagnostic Tree" (Lỗi do Search, do Rerank hay do LLM).
    *   Đưa ra gợi ý sửa lỗi (ví dụ: tăng chunk size, đổi prompt).

## ✅ Trạng thái
- [x] Đã fix lỗi `AttributeError` khi truy cập dữ liệu Pandas.
- [x] Đã cấu hình `RunConfig` cực kỳ an toàn (Timeout 600s, Max Workers 1) để không bị Google khóa API.
- [x] Đã tạo template báo cáo tự động.
