# Sprint 02: M2 — Hybrid Search (BM25 + Dense)

## 🎯 Mục tiêu (Plan.md)
Xây dựng hệ thống tìm kiếm kết hợp (Hybrid Search) để tận dụng ưu điểm của cả tìm kiếm từ khóa (Keyword) và tìm kiếm ngữ nghĩa (Semantic).

## 🔄 Luồng xử lý (Workflow)

```mermaid
graph LR
    Q[User Question] --> B[BM25 Search]
    Q --> D[Dense Vector Search]
    B --> BR[Rank List B]
    D --> DR[Rank List D]
    BR --> RRF[Reciprocal Rank Fusion]
    DR --> RRF
    RRF --> TopK[Unified Top-K Results]
```

1.  **BM25 (Lexical Search)**:
    *   Sử dụng `underthesea` để tách từ tiếng Việt (Word Segmentation).
    *   Đánh chỉ mục bằng thuật toán BM25Okapi.
    *   *Ưu điểm*: Bắt chính xác các danh từ riêng, mã số, hoặc thuật ngữ chuyên ngành.
2.  **Dense Search (Vector Search)**:
    *   Sử dụng model `bge-m3` để tạo vector cho chunks.
    *   Lưu trữ vào Database **Qdrant** (port 6333).
    *   Sử dụng tìm kiếm Cosine Similarity.
    *   *Ưu điểm*: Tìm được nội dung tương đồng dù không trùng từ khóa.
3.  **Reciprocal Rank Fusion (RRF)**:
    *   Gộp kết quả từ BM25 và Dense.
    *   Tính điểm mới theo công thức: `score = Σ 1 / (k + rank)`.
    *   *Kết quả*: Trả về Top-K kết quả cân bằng nhất.

## ✅ Trạng thái
- [x] Đã kết nối Qdrant ổn định.
- [x] Đã xử lý tương thích với `qdrant-client` v1.17 (sử dụng `query_points`).
- [x] Đã implement cơ chế gộp RRF chuẩn.
