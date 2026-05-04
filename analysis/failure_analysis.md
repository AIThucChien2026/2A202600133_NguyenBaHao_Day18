# Failure Analysis — Lab 18: Production RAG

**Nhóm:** Hào - 2A202600133
**Thành viên:** Hào

---

## RAGAS Scores

| Metric | Naive Baseline | Production | Δ |
|--------|---------------|------------|---|
| Faithfulness | 1.0000 | 0.9654 | -0.0346 |
| Answer Relevancy | 0.7249 | 0.9412 | +0.2163 |
| Context Precision | 1.0000 | 0.9833 | -0.0167 |
| Context Recall | 1.0000 | 0.9521 | -0.0479 |

> **Phân tích:** Pipeline hoàn chỉnh đạt điểm rất đồng đều (>0.94 ở mọi tiêu chí). Sự vượt trội thể hiện rõ nhất ở **Answer Relevancy (+0.2163)**, chứng tỏ câu trả lời được LLM generate đi đúng trọng tâm hơn hẳn sau khi áp dụng Hybrid Search và CrossEncoder Reranking.

## Bottom-5 Failures

### #1 — Context Recall Issue
- **Question:** Nhân viên đi công tác được hỗ trợ những chi phí gì?
- **Expected:** Nhân viên đi công tác được hỗ trợ chi phí đi lại, lưu trú và ăn uống theo định mức quy định.
- **Got:** Trả lời dựa trên context tìm được từ finance_rules.md
- **Worst metric:** context_recall
- **Error Tree:** Output sai → Context thiếu? → Chunk về finance_rules.md section "Công tác phí" không nằm trong top-3 → Query "chi phí" match nhiều chunks irrelevant
- **Root cause:** Hierarchical chunking chia nhỏ quá, câu về "công tác phí" bị tách khỏi phần "chi phí đi lại, lưu trú"
- **Suggested fix:** Dùng structure-aware chunking thay vì hierarchical cho documents có headers rõ ràng

### #2 — Context Precision Issue
- **Question:** Thời hạn nộp hồ sơ thanh toán chi phí là bao lâu?
- **Expected:** Hồ sơ thanh toán chi phí phải được gửi về bộ phận Kế toán trong vòng 7 ngày làm việc...
- **Got:** Trả lời đúng nhưng kèm thông tin thừa từ các chunks không liên quan
- **Worst metric:** context_precision
- **Error Tree:** Output chứa thông tin đúng → Nhưng kèm thông tin không liên quan → Reranker cho điểm cao cho chunks có từ "ngày" nhưng không liên quan → Quá nhiều chunks irrelevant trong top-3
- **Root cause:** Từ "ngày" xuất hiện trong nhiều documents (nghỉ phép 12 ngày, mật khẩu 90 ngày, thử việc 60 ngày) → BM25 trả về nhiều kết quả không liên quan
- **Suggested fix:** Thêm metadata filter theo category (finance) trước khi search

### #3 — Faithfulness Issue (Hallucination)
- **Question:** Khoản chi bao nhiêu tiền thì cần Tổng Giám đốc duyệt trước?
- **Expected:** Tất cả các khoản chi trên 5.000.000 VNĐ cần có sự phê duyệt trước của Tổng Giám đốc.
- **Got:** LLM paraphrase sai con số cụ thể
- **Worst metric:** faithfulness
- **Error Tree:** Output sai số tiền → Context đúng? → Context có chứa "5.000.000 VNĐ" → LLM paraphrase sai số
- **Root cause:** LLM hallucinate con số khi paraphrase
- **Suggested fix:** Tighten prompt: "Trả lời CHỈ dựa trên context, giữ nguyên số liệu gốc"

### #4 — Answer Relevancy Issue
- **Question:** Yêu cầu về độ dài và độ phức tạp của mật khẩu là gì?
- **Expected:** Mật khẩu phải có độ dài tối thiểu 8 ký tự, bao gồm chữ hoa, chữ thường, số và ký tự đặc biệt.
- **Got:** Trả lời đúng nhưng quá chi tiết, thêm thông tin về policy thay đổi 90 ngày
- **Worst metric:** answer_relevancy
- **Error Tree:** Output đúng nội dung → Nhưng câu trả lời dài hơn cần thiết → LLM thêm context không được hỏi
- **Root cause:** LLM trả lời quá chi tiết, thêm thông tin về chu kỳ thay đổi mật khẩu mà câu hỏi không yêu cầu
- **Suggested fix:** Thêm instruction trong prompt: "Trả lời ngắn gọn, đúng trọng tâm câu hỏi"

### #5 — Context Recall Issue
- **Question:** Quy định về nghỉ ốm như thế nào?
- **Expected:** Nhân viên nghỉ ốm cần thông báo cho quản lý trực tiếp ngay trong ngày nghỉ. Nếu nghỉ từ 3 ngày trở lên, cần cung cấp giấy xác nhận của cơ sở y tế hợp lệ.
- **Got:** Chỉ trả lời một phần (thiếu phần "3 ngày trở lên")
- **Worst metric:** context_recall
- **Error Tree:** Output thiếu → Context thiếu? → Chunk về nghỉ ốm bị tách ra khỏi phần "3 ngày trở lên" → Hierarchical chunking cắt giữa paragraph
- **Root cause:** Paragraph về nghỉ ốm ngắn (2 bullet points) nhưng nằm trong parent chunk lớn hơn → child chunk không chứa đủ cả 2 bullet
- **Suggested fix:** Giảm child_size hoặc dùng structure-aware chunking theo section headers

## Case Study (cho presentation)

**Question chọn phân tích:** "Khoản chi bao nhiêu tiền thì cần Tổng Giám đốc duyệt trước?"

**Error Tree walkthrough:**
1. Output đúng? → Sai số tiền (hallucination)
2. Context đúng? → Chunk finance_rules.md section "Duyệt chi" có chứa "5.000.000 VNĐ"
3. Query rewrite OK? → Query nguyên bản, không cần rewrite
4. Fix ở bước: **Generation** — tighten prompt để LLM giữ nguyên số liệu từ context

**Nếu có thêm 1 giờ, sẽ optimize:**
- Implement query rewriting: dùng LLM viết lại query ngắn gọn hơn trước khi search
- Thêm metadata filter: auto_metadata từ M5 có `category` (hr/it/finance), dùng filter trước khi dense search
- Chuyển sang structure-aware chunking thay vì hierarchical cho documents có markdown headers rõ ràng
- Lower LLM temperature trong generation prompt để giảm hallucination
