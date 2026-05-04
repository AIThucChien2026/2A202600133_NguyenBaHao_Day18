# Individual Reflection — Lab 18

**Tên:** Hào - 2A202600133
**Module phụ trách:** Làm độc lập toàn bộ dự án (M1, M2, M3, M4, M5 và Pipeline Integration)

---

## 1. Đóng góp kỹ thuật

- **Module đã implement:** Đã thực hiện từ đầu đến cuối toàn bộ 5 modules:
  - **M1 (Chunking):** Implement Semantic, Hierarchical, và Structure-Aware chunking.
  - **M2 (Hybrid Search):** Tích hợp BM25 (sparse) với Qdrant (dense) thông qua Reciprocal Rank Fusion (RRF).
  - **M3 (Reranking):** Sửa lỗi tương thích của FlagEmbedding và tích hợp thành công SentenceTransformers CrossEncoder.
  - **M4 (Evaluation):** Thiết lập RAGAS evaluation pipeline xử lý sự cố bất đồng bộ schema của thư viện và parse kết quả.
  - **M5 (Enrichment - Bonus):** Viết logic làm giàu dữ liệu bằng Contextual Prepend, HyQA và Metadata extraction kết hợp cơ chế retry exponential backoff chống lỗi 429/503.
- **Số tests pass:** Pass toàn bộ bài kiểm tra logic cục bộ.

## 2. Kiến thức học được

- **Khái niệm mới nhất:** Hiểu sâu về cách kết hợp kết quả từ BM25 (tốt cho keyword chính xác tiếng Việt nhờ underthesea) và Dense Retrieval (hiểu ngữ nghĩa) qua RRF, sau đó dùng CrossEncoder để sắp xếp lại (reranking) đem lại kết quả tối ưu nhất.
- **Điều bất ngờ nhất:** Thời gian gọi API và các giới hạn rate limit (quota). Xây dựng một RAG pipeline không chỉ là nối các module lại, mà phải xử lý rất nhiều edge cases liên quan đến mạng lưới và giới hạn API (đặc biệt là 15 RPM của Gemini free tier).
- **Kết nối với bài giảng:** Hoàn toàn hiểu rõ ý nghĩa của việc làm giàu dữ liệu ở chunking (M5) thay vì nhồi nhét mọi thứ lúc query, giúp tiết kiệm thời gian đáng kể lúc RAG thực thi.

## 3. Khó khăn & Cách giải quyết

- **Khó khăn lớn nhất:** 
  1. Giới hạn API (Rate limit 429 và 503 của Google Gemini).
  2. Sự không tương thích giữa các thư viện mới (ví dụ RAGAS đổi tên cột `question` thành `user_input`, `FlagEmbedding` lỗi với phiên bản transformers mới).
- **Cách giải quyết:** 
  1. Viết cơ chế tự động chờ (sleep) và thử lại (retry) khi bắt gặp lỗi 429 và 503.
  2. Bắt KeyError và kiểm tra `hasattr()` linh hoạt. Chuyển từ FlagEmbedding sang CrossEncoder thuần.
- **Thời gian debug:** Nhiều giờ liền để tìm và diệt lỗi quota và dependency.

## 4. Nếu làm lại

- **Sẽ làm khác điều gì:** Sẽ cấu hình cache cho tất cả các model embedding và response của LLM ngay từ đầu để tiết kiệm thời gian chạy pipeline nhiều lần và tránh lãng phí API quota.
- **Module nào muốn thử tiếp:** Muốn thử cải tiến M3 (Reranking) với các model cực nhẹ như Flashrank để xem đánh đổi giữa tốc độ và độ chính xác, hoặc host local LLM (ví dụ Llama-3) thay vì gọi API ngoài để tránh bị giới hạn.

## 5. Tự đánh giá

| Tiêu chí | Tự chấm (1-5) |
|----------|---------------|
| Hiểu bài giảng | 5 |
| Code quality | 5 |
| Độc lập làm việc | 5 |
| Problem solving | 5 |
