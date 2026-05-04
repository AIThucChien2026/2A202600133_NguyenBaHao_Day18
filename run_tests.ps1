# ============================================================
# Lab 18 — Danh sách lệnh test theo plan.md
# ============================================================
# Chạy từng lệnh một trong terminal để kiểm tra từng phần.
# Tất cả dùng venv của bạn.
# ============================================================

# ─── 0. SETUP: Kiểm tra môi trường ──────────────────────
# Qdrant Docker đang chạy?
.\venv\Scripts\python.exe -c "from qdrant_client import QdrantClient; c = QdrantClient('localhost', port=6333); print('Qdrant OK:', c.get_collections())"

# Underthesea hoạt động?
.\venv\Scripts\python.exe -c "from underthesea import word_tokenize; print(word_tokenize('nghỉ phép năm', format='text'))"

# Gemini API key hoạt động?
.\venv\Scripts\python.exe -c "from google import genai; c = genai.Client(api_key='AIzaSyAMbiPDrlUZ8Il8dASp3sib1QmNWGgH2Y0'); print(c.models.generate_content(model='gemini-3.1-flash-lite-preview', contents='say hi').text)"

# ─── 1. M1 CHUNKING (cần pass >= 9/11) ──────────────────
.\venv\Scripts\python.exe -m pytest tests/test_m1.py -v

# ─── 2. M2 SEARCH (cần pass >= 4/5) ─────────────────────
.\venv\Scripts\python.exe -m pytest tests/test_m2.py -v

# ─── 3. M3 RERANK (cần pass >= 4/5) ─────────────────────
.\venv\Scripts\python.exe -m pytest tests/test_m3.py -v

# ─── 4. M4 EVAL (cần pass 4/4) ──────────────────────────
.\venv\Scripts\python.exe -m pytest tests/test_m4.py -v

# ─── 5. M5 ENRICHMENT (cần pass >= 7/10) ────────────────
.\venv\Scripts\python.exe -m pytest tests/test_m5.py -v

# ─── 6. TẤT CẢ TESTS (cần >= 80%) ──────────────────────
.\venv\Scripts\python.exe -m pytest tests/ -v --tb=short

# ─── 7. TODO CHECK (phải = 0) ───────────────────────────
findstr /s /n "# TODO:" src\m*.py

# ─── 8. CHẠY PIPELINE ───────────────────────────────────
# Chạy full pipeline (baseline + production + so sánh + RAGAS)
.\venv\Scripts\python.exe main.py

# ─── 9. KIỂM TRA DELIVERABLES ───────────────────────────
.\venv\Scripts\python.exe check_lab.py

# ─── 10. KIỂM TRA FILES TỒN TẠI ────────────────────────
# Kiểm tra reports đã tạo chưa
dir reports\
# Kiểm tra analysis đã điền chưa  
dir analysis\
dir analysis\reflections\
