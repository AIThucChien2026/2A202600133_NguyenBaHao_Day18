# Sprint 01: M1 — Advanced Chunking Strategy

## 🎯 Mục tiêu (Plan.md)
Triển khai các chiến lược cắt nhỏ văn bản (chunking) thông minh thay vì cắt theo độ dài cố định, nhằm giữ trọn ngữ nghĩa và cấu trúc tài liệu.

## 🔄 Luồng xử lý (Workflow)

```mermaid
graph TD
    A["Raw Document"] --> B{"Strategy Select"}
    B -- "Semantic" --> C["Sentence Embeddings"]
    C --> D["Cosine Similarity"]
    D --> E{"Below Threshold?"}
    E -- "Yes" --> F["New Chunk"]
    E -- "No" --> G["Keep Merging"]
    
    B -- "Hierarchical" --> H["Parent Chunk ~2KB"]
    H --> I["Child Chunks ~256B"]
    
    B -- "Structure" --> J["Markdown Headers"]
    J --> K["Keep Tables/Lists Together"]
```

1.  **Semantic Chunking**:
    *   Sử dụng model `all-MiniLM-L6-v2` để chuyển đổi từng câu thành vector (embedding).
    *   Tính toán độ tương đồng Cosine giữa các câu liên tiếp.
    *   Nếu độ tương đồng thấp hơn `SEMANTIC_THRESHOLD` (0.85) → Tách thành chunk mới.
    *   *Kết quả*: Chunks chứa các nội dung cùng chủ đề.
2.  **Hierarchical Chunking (Parent-Child)**:
    *   **Parent**: Gom các đoạn văn cho đến khi đạt ~2048 ký tự (để giữ ngữ cảnh rộng).
    *   **Child**: Chia nhỏ Parent thành các đoạn ~256 ký tự (để tìm kiếm chính xác).
    *   *Mục đích*: Khi tìm thấy Child, RAG sẽ trả về Parent cho LLM đọc.
3.  **Structure-Aware**:
    *   Dựa vào các thẻ Markdown (`#`, `##`, `###`) để tách section.
    *   Giữ nguyên khối bảng biểu hoặc danh sách trong cùng 1 chunk.

## ✅ Trạng thái
- [x] Đã implement cả 3 chiến lược.
- [x] Đã có hàm `compare_strategies` để đo thông số (Count, Avg Len, Min/Max).
- [x] Đã tối ưu cache model `SentenceTransformer` để không load lại nhiều lần.
