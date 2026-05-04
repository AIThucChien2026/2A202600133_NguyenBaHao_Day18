# 🚀 Lab 18: Production RAG Pipeline — Kế hoạch triển khai

> **Mục tiêu:** Implement toàn bộ 5 modules cá nhân + ghép pipeline nhóm + chạy RAGAS evaluation + viết báo cáo  
> **Repo:** `Day18-Track3-Production-RAG`  
> **Tổng điểm:** 100 + 10 bonus

---

## Tổng quan kiến trúc

```mermaid
flowchart LR
    subgraph "Phần A: Cá nhân (60đ)"
        M1["M1: Chunking\n(semantic, hierarchical,\nstructure-aware)"]
        M2["M2: Hybrid Search\n(BM25 + Dense + RRF)"]
        M3["M3: Reranking\n(CrossEncoder + Benchmark)"]
        M4["M4: RAGAS Evaluation\n(4 metrics + failure analysis)"]
        M5["M5: Enrichment\n(summarize, HyQA, contextual,\nmetadata)"]
    end

    subgraph "Phần B: Nhóm (40đ)"
        PP["pipeline.py\nGhép M1→M2→M3→LLM→M4"]
        FA["Failure Analysis\n(Bottom-5 + Error Tree)"]
        GR["Group Report\n+ Reflection cá nhân"]
    end

    M1 --> PP
    M2 --> PP
    M3 --> PP
    M5 --> PP
    PP --> M4
    M4 --> FA
    FA --> GR
```

---

## Trạng thái hiện tại

| Thành phần | Trạng thái | Ghi chú |
|------------|-----------|---------|
| Tất cả module `src/m*.py` | ❌ Chỉ có scaffold + TODO | Mọi hàm đều `return []` hoặc `return {}` |
| `test_set.json` | ⚠️ Chỉ có 1 câu placeholder | Cần tạo 20 Q&A pairs thật |
| `data/` | ✅ Có 2 file PDF | Nhưng cần thêm `.md` files (pipeline đọc `.md`) |
| `pipeline.py` | ⚠️ Scaffold | TODO LLM generation |
| `analysis/` | ⚠️ Template trống | Cần điền sau khi chạy pipeline |
| `reports/` | ❌ Trống | Auto-generated sau khi chạy `main.py` |

> [!WARNING]
> **`test_set.json` hiện chỉ có 1 câu joke!** Cần tạo bộ 20 Q&A pairs dựa trên data thực trong `data/` để RAGAS evaluation hoạt động.

> [!IMPORTANT]
> **`data/` folder chỉ có PDF, không có `.md` files.** `load_documents()` chỉ đọc `*.md`. Cần:
> 1. Chuyển PDF → markdown, HOẶC
> 2. Tạo sample `.md` files tiếng Việt (HR policy, IT guidelines, etc.)

---

## Open Questions

> [!IMPORTANT]
> 1. **Bạn làm 1 mình hay có nhóm?** Nếu 1 mình thì focus M1 + M2 (core). Nếu có nhóm thì phân module.
> 2. **API keys nào bạn có?** Cần `OPENAI_API_KEY` cho M5 (Enrichment) và LLM generation trong pipeline. Nếu không có, dùng extractive fallback.
> 3. **Data nguồn:** Bạn muốn dùng 2 file PDF có sẵn (BCTC.pdf, Nghị định 13) hay tạo sample `.md` mới? Vì `load_documents()` chỉ đọc `*.md`.
> 4. **Docker:** Bạn đã cài Docker chưa? Qdrant cần chạy qua Docker cho Dense Search (M2).

---

## Sprint 0: Setup Môi trường
**Thời gian ước tính:** 15 phút

### Việc cần làm

- [ ] Cài dependencies: `pip install -r requirements.txt`
- [ ] Cài thêm nếu thiếu: `underthesea`, `rank-bm25`, `sentence-transformers`, `FlagEmbedding`, `ragas`, `qdrant-client`
- [ ] Khởi động Qdrant: `docker compose up -d` (hoặc `docker run -p 6333:6333 qdrant/qdrant`)
- [ ] Tạo `.env` từ `.env.example`, điền API keys
- [ ] **Tạo `data/*.md` files** — ít nhất 3 file markdown tiếng Việt (HR policy, IT guidelines, Finance)
- [ ] **Tạo `test_set.json`** — 20 Q&A pairs dựa trên data thực

### Kiểm tra

```bash
python -c "from qdrant_client import QdrantClient; c = QdrantClient('localhost', port=6333); print(c.get_collections())"
python -c "from underthesea import word_tokenize; print(word_tokenize('nghỉ phép năm', format='text'))"
```

---

## Sprint 1: Module 1 — Advanced Chunking
**File:** [m1_chunking.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/m1_chunking.py)  
**Test:** [test_m1.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/tests/test_m1.py) (11 tests)

### TODO chi tiết

#### TODO 1: `chunk_semantic()` (line 75–100)
- Split text thành sentences bằng regex `(?<=[.!?])\s+|\n\n`
- Encode bằng `SentenceTransformer("all-MiniLM-L6-v2")`
- So sánh cosine similarity giữa các câu liên tiếp
- Tách chunk mới khi `sim < threshold`
- Return `list[Chunk]` với metadata `{"strategy": "semantic", "chunk_index": i}`

#### TODO 2: `chunk_hierarchical()` (line 123–139)
- Gom paragraphs đến khi đạt `parent_size` → 1 parent chunk
- Gán `parent_id = f"parent_{index}"`
- Slide window `child_size` trên mỗi parent → tạo children
- Mỗi child có `parent_id` link về parent
- Return `(parents, children)`

#### TODO 3: `chunk_structure_aware()` (line 158–183)
- Regex split `^#{1,3}\s+.+$` (markdown headers)
- Pair header + content → 1 chunk
- Metadata: `{"section": header_text, "strategy": "structure"}`

#### TODO 4: `compare_strategies()` (line 196–206)
- Chạy cả 4 strategies trên mỗi document
- Thu thập stats: `num_chunks, avg_length, min_length, max_length`
- Return dict với keys: `basic, semantic, hierarchical, structure`

### Tiêu chí pass

```bash
pytest tests/test_m1.py -v   # Cần pass ≥ 9/11 tests
```

---

## Sprint 2: Module 2 — Hybrid Search
**File:** [m2_search.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/m2_search.py)  
**Test:** [test_m2.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/tests/test_m2.py) (5 tests)

### TODO chi tiết

#### TODO 1: `segment_vietnamese()` (line 21–25)
```python
from underthesea import word_tokenize
return word_tokenize(text, format="text")
```

#### TODO 2: `BM25Search.index()` (line 36–42)
- Lưu documents
- Segment Vietnamese cho mỗi chunk text → split by space → tokenized list
- Tạo `BM25Okapi(corpus_tokens)`

#### TODO 3: `BM25Search.search()` (line 46–51)
- Segment query → tokenize
- `get_scores()` → sort descending → top-k
- Return `SearchResult` với `method="bm25"`

#### TODO 4: `DenseSearch.index()` (line 68–75)
- Recreate Qdrant collection (COSINE, dim=1024)
- Encode texts bằng `bge-m3`
- Upload `PointStruct` với payload

#### TODO 5: `DenseSearch.search()` (line 79–83)
- Encode query → `client.search()` → top-k
- Return `SearchResult` với `method="dense"`

#### TODO 6: `reciprocal_rank_fusion()` (line 89–96)
- Merge rankings: `score(d) = Σ 1/(k + rank + 1)`
- Sort descending → top-k
- Return `SearchResult` với `method="hybrid"`

### Tiêu chí pass

```bash
pytest tests/test_m2.py -v   # Cần pass ≥ 4/5 tests
```

> [!NOTE]
> Test M2 không cần Qdrant chạy (BM25 tests là in-memory). Dense search cần Qdrant Docker.

---

## Sprint 3: Module 3 — Reranking
**File:** [m3_rerank.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/m3_rerank.py)  
**Test:** [test_m3.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/tests/test_m3.py) (5 tests)

### TODO chi tiết

#### TODO 1: `CrossEncoderReranker._load_model()` (line 26–31)
```python
# Option A (khuyến nghị):
from FlagEmbedding import FlagReranker
self._model = FlagReranker(self.model_name, use_fp16=True)

# Option B (backup):
from sentence_transformers import CrossEncoder
self._model = CrossEncoder(self.model_name)
```

#### TODO 2: `CrossEncoderReranker.rerank()` (line 36–45)
- Tạo pairs `[(query, doc["text"]) ...]`
- Compute scores → sort descending → top-k
- Return `RerankResult` với `rerank_score`, `rank`

#### TODO 3: `FlashrankReranker.rerank()` (line 54–57) — Optional

#### TODO 4: `benchmark_reranker()` (line 62–69)
- Chạy `n_runs` lần, đo `time.perf_counter()`
- Return `{"avg_ms", "min_ms", "max_ms"}`

### Tiêu chí pass

```bash
pytest tests/test_m3.py -v   # Cần pass ≥ 4/5 tests
```

---

## Sprint 4: Module 4 — RAGAS Evaluation
**File:** [m4_eval.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/m4_eval.py)  
**Test:** [test_m4.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/tests/test_m4.py) (4 tests)

### TODO chi tiết

#### TODO 1: `evaluate_ragas()` (line 31–47)
- Dùng `ragas.evaluate()` với 4 metrics: faithfulness, answer_relevancy, context_precision, context_recall
- Tạo `Dataset.from_dict()` → evaluate → extract scores
- Return dict aggregate + per_question `EvalResult` list

#### TODO 2: `failure_analysis()` (line 52–64)
- Tính `avg_score` cho mỗi question
- Sort ascending → lấy `bottom_n`
- Map worst metric → diagnosis + suggested_fix:

| Metric thấp nhất | Diagnosis | Fix |
|---|---|---|
| `faithfulness < 0.85` | LLM hallucinating | Tighten prompt, lower temperature |
| `context_recall < 0.75` | Missing relevant chunks | Improve chunking or add BM25 |
| `context_precision < 0.75` | Too many irrelevant chunks | Add reranking or metadata filter |
| `answer_relevancy < 0.80` | Answer doesn't match question | Improve prompt template |

### Tiêu chí pass

```bash
pytest tests/test_m4.py -v   # Cần pass 4/4 tests
```

> [!WARNING]
> **RAGAS + M4 là điểm liệt!** Nếu M4 không implement → điểm nhóm bị cap ở 20/40.

---

## Sprint 5: Module 5 — Enrichment Pipeline (Bonus +3)
**File:** [m5_enrichment.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/m5_enrichment.py)  
**Test:** [test_m5.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/tests/test_m5.py) (10 tests)

### TODO chi tiết

#### TODO 1: `summarize_chunk()` (line 41–58)
- **Có API:** Dùng OpenAI `gpt-4o-mini` tóm tắt 2-3 câu
- **Không API:** Extractive — lấy 2 câu đầu

#### TODO 2: `generate_hypothesis_questions()` (line 76–93)
- LLM generate N câu hỏi mà chunk có thể trả lời
- Hoặc rule-based: tạo câu hỏi từ keywords

#### TODO 3: `contextual_prepend()` (line 111–128)
- LLM viết 1 câu context mô tả chunk
- Prepend vào đầu chunk text
- **QUAN TRỌNG:** phải giữ original text (test kiểm tra)

#### TODO 4: `extract_metadata()` (line 144–160)
- LLM extract JSON: `{topic, entities, category, language}`
- Hoặc rule-based fallback

#### TODO 5: `enrich_chunks()` (line 186–205)
- Chạy pipeline trên list chunks theo `methods` parameter
- Return `EnrichedChunk` với `original_text` preserved

### Tiêu chí pass

```bash
pytest tests/test_m5.py -v   # Cần pass ≥ 7/10 tests
```

---

## Sprint 6: Pipeline Integration (Phần Nhóm)
**File:** [pipeline.py](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/src/pipeline.py)

### Việc cần làm

- [ ] Đảm bảo `build_pipeline()` chạy không lỗi (M1 → M5 → M2 → M3)
- [ ] **Implement LLM generation** trong `run_query()` (line 60–69):
  - Dùng OpenAI `gpt-4o-mini` để generate answer từ contexts
  - System prompt: "Trả lời CHỈ dựa trên context"
  - Nếu không có API → dùng fallback (lấy context đầu tiên)
- [ ] Chạy `python src/pipeline.py` → tạo `ragas_report.json`
- [ ] Chạy `python main.py` → tạo cả naive baseline + production + so sánh
- [ ] Đo latency từng bước (Bonus +2)

### Tiêu chí pass

```bash
python src/pipeline.py   # Exit code 0
python main.py           # Tạo reports/ thành công
```

---

## Sprint 7: Báo cáo & Deliverables

### 7.1 Tạo Test Set (bắt buộc trước khi chạy pipeline)

- [ ] Tạo `test_set.json` với 20 Q&A pairs:
```json
[
  {"question": "Nhân viên được nghỉ phép năm bao nhiêu ngày?", "ground_truth": "12 ngày làm việc mỗi năm"},
  ...
]
```

### 7.2 Group Report

- [ ] Điền [analysis/group_report.md](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/analysis/group_report.md):
  - Thành viên & phân công module
  - Bảng RAGAS scores (Naive vs Production vs Δ)
  - Key findings: biggest improvement, biggest challenge, surprise finding
  - Presentation notes

### 7.3 Failure Analysis

- [ ] Điền [analysis/failure_analysis.md](file:///d:/Du_lieu_volume_D/AI_vinuni_Lab/2A202600133_lab_18/Day18-Track3-Production-RAG/analysis/failure_analysis.md):
  - RAGAS scores comparison
  - Bottom-5 failures: question, expected, got, worst metric, Error Tree, root cause, suggested fix
  - Case study cho presentation
  - "Nếu có thêm 1 giờ" optimization plan

### 7.4 Individual Reflection (bắt buộc)

- [ ] Tạo `analysis/reflections/reflection_[Tên].md` từ template:
  - Đóng góp kỹ thuật: module nào, hàm nào, tests pass
  - Kiến thức học được + kết nối bài giảng
  - Khó khăn & cách giải quyết
  - Tự đánh giá 1-5

### 7.5 Final Check

- [ ] Xóa hết `# TODO:` markers trong `src/m*.py`
- [ ] Chạy `python check_lab.py` → không lỗi
- [ ] Chạy `ruff check src/` → clean
- [ ] Chạy `pytest tests/ -v` → ≥ 80% pass

```bash
python main.py          # Tạo reports/
python check_lab.py     # Kiểm tra định dạng
```

---

## Thứ tự thực hiện (khuyến nghị)

```mermaid
gantt
    title Thứ tự triển khai Lab 18
    dateFormat X
    axisFormat %s

    section Setup
    Sprint 0 - Setup & Data      :s0, 0, 15

    section Cá nhân
    Sprint 1 - M1 Chunking       :s1, 15, 35
    Sprint 2 - M2 Search         :s2, 35, 55
    Sprint 3 - M3 Rerank         :s3, 55, 70
    Sprint 4 - M4 Eval           :s4, 70, 85
    Sprint 5 - M5 Enrichment     :s5, 85, 100

    section Nhóm
    Sprint 6 - Pipeline          :s6, 100, 115
    Sprint 7 - Báo cáo           :s7, 115, 130
```

> [!TIP]
> **Nếu làm 1 mình:** Ưu tiên M1 → M2 → M4 → Pipeline → Báo cáo. M3 và M5 có thể dùng fallback.

---

## Verification Plan

### Automated Tests
```bash
# Từng module
pytest tests/test_m1.py -v
pytest tests/test_m2.py -v
pytest tests/test_m3.py -v
pytest tests/test_m4.py -v
pytest tests/test_m5.py -v

# Tổng hợp
pytest tests/ -v --tb=short

# Lint
ruff check src/

# TODO check
grep -r "# TODO:" src/m*.py   # Phải = 0

# Full check
python check_lab.py
```

### Pipeline Test
```bash
python naive_baseline.py   # Chạy baseline trước
python src/pipeline.py     # Chạy production pipeline
python main.py             # Chạy tất cả + so sánh
```

### Deliverables Checklist
| File | Bắt buộc | Trạng thái |
|------|---------|-----------|
| `src/m1_chunking.py` — implement all TODOs | ✅ | ❌ |
| `src/m2_search.py` — implement all TODOs | ✅ | ❌ |
| `src/m3_rerank.py` — implement all TODOs | ✅ | ❌ |
| `src/m4_eval.py` — implement all TODOs | ✅ | ❌ |
| `src/m5_enrichment.py` — implement all TODOs | ⭐ Bonus | ❌ |
| `src/pipeline.py` — LLM generation | ✅ | ❌ |
| `test_set.json` — 20 Q&A pairs | ✅ | ❌ |
| `data/*.md` — sample documents | ✅ | ❌ |
| `reports/ragas_report.json` | ✅ | ❌ |
| `reports/naive_baseline_report.json` | ⭐ Optional | ❌ |
| `analysis/failure_analysis.md` | ✅ | ❌ Template trống |
| `analysis/group_report.md` | ✅ | ❌ Template trống |
| `analysis/reflections/reflection_[Tên].md` | ✅ | ❌ |

---

## Rubric Tóm tắt

| Phần | Tiêu chí | Điểm |
|------|---------|------|
| **A1** | Module logic đúng | 15 |
| **A2** | Tests pass (≥80% = 12đ) | 15 |
| **A3** | Vietnamese handling (underthesea, bge-m3) | 10 |
| **A4** | Code quality (comments, type hints) | 10 |
| **A5** | Tất cả TODO hoàn thành | 10 |
| **B1** | Pipeline chạy end-to-end | 10 |
| **B2** | RAGAS ≥ 0.75 (any metric) | 10 |
| **B3** | Failure analysis có insight | 10 |
| **B4** | Presentation rõ ràng | 10 |
| **Bonus** | Faithfulness ≥ 0.85 | +5 |
| **Bonus** | Enrichment integrated | +3 |
| **Bonus** | Latency breakdown | +2 |
| | **TỔNG** | **100 + 10** |

> [!CAUTION]
> **Điểm liệt:** Không có RAGAS evaluation (M4) hoặc không có failure analysis → điểm nhóm bị cap ở 20/40.
> 
> **Trừ thủ tục:** `check_lab.py` báo lỗi → -5 điểm.
