# AI4Docs - Backend Implementation Progress

> Last updated: 2026-05-02

## Phase 0: Foundation
- [x] Create RULE.md
- [x] Create PROGRESS_BACKEND.md
- [x] Create ASCII architecture diagrams
- [x] Create API specification
- [x] Create docker-compose.yml and Dockerfiles

## Phase 1: Database & Models
- [x] PostgreSQL + pgvector setup (docker-compose)
- [x] Alembic configuration
- [x] Project model
- [x] Document model
- [x] DocumentSection model
- [x] Task model
- [x] CrawlJob model
- [x] LLMConfig model
- [x] Highlight model
- [x] StorageAudit model

## Phase 2: Core Infrastructure
- [x] FastAPI app factory (main.py)
- [x] Settings / config module
- [x] Database connection & session management
- [x] Celery app configuration
- [x] Redis connection (via Celery)
- [x] LLM router (High/Med/Low)
- [x] LLM client (OpenAI-compatible + Ollama)

## Phase 3: Document Processing
- [x] Document parser (PDF, DOCX, TXT, MD)
- [x] Section extractor (ordered sections)
- [x] OCR engine (RapidOCR + EasyOCR fallback)
- [x] Formula extractor placeholder (pix2tex)
- [x] Document upload endpoint
- [x] Document CRUD endpoints

## Phase 4: Translation Pipeline
- [x] Translation engine
- [x] Celery translation task
- [x] Progress tracking
- [x] Translation endpoints
- [x] Section retrieval endpoints

## Phase 5: Crawler Integration
- [x] Crawl4AI client wrapper
- [x] JS hook configuration support
- [x] OCR fallback for encrypted content (via Crawl4AI screenshot)
- [x] Celery crawl task
- [x] Crawler endpoints

## Phase 6: Agent System
- [x] Research agent
- [x] Summarize agent
- [x] Formula agent
- [x] Ask agent
- [x] Highlight endpoints
- [x] Agent result storage

## Phase 7: Search System
- [x] Semantic search (pgvector)
- [x] Keyword search (PostgreSQL full-text)
- [x] Search endpoints

## Phase 8: Export System
- [x] PDF exporter
- [x] TXT exporter
- [x] MD exporter
- [x] Bilingual export option
- [x] Export endpoints

## Phase 9: Storage Management
- [x] Storage audit endpoints
- [x] Cleanup endpoints
- [x] Storage monitoring endpoints

## Phase 10: Settings & LLM Config
- [x] LLM config CRUD
- [x] Default config initialization (via .env)
- [x] Settings endpoints
- [x] Test connection endpoint

## Remaining / Known Issues
- [x] pgvector extension auto-creation on startup (`database.py` — requires image rebuild)
- [x] Pydantic v2 UUID validation error in response schemas (`schemas/__init__.py` — fixed all `id`/`project_id`/etc. fields from `str` to `uuid.UUID`)
- [x] Celery worker async SQLAlchemy engine bound to wrong event loop (`tasks/celery_app.py` — create engine inside task coroutine + dispose after use)
- [x] Ollama on Windows host unreachable from Docker containers (`docker-compose.yml` — use `host.docker.internal:11434`, documented `OLLAMA_HOST=0.0.0.0` requirement)
- [x] MissingGreenlet in `storage_summary` (`api/storage.py` — eager load `Project.documents` via `selectinload`)
- [x] Auto-detect Ollama models endpoint (`api/llm_config.py` — `GET /ollama-models` proxy to Ollama `/api/tags`)
- [x] PDF/DOCX/TXT extraction now outputs Markdown instead of plain text (`core/document_parser.py` — added `pymupdf4llm`, DOCX style-to-Markdown, TXT heading split)
- [x] Large PDF (600 pages / 15 MB) upload blocked by nginx default 1 MB limit (`frontend/nginx.conf` — added `client_max_body_size 100M`)
- [x] Large PDF parsing performance: too many sections caused slow DB inserts (`tasks/celery_app.py` — batch insert 100 sections at a time + Celery progress reporting)
- [x] PDF parsing now splits by heading hierarchy instead of per-page (`core/document_parser.py` — supports Markdown headings, numbered sections `1.1.1`, Chapter/Appendix, Roman numerals; each heading becomes its own box)
- [x] Formula detection & image extraction from PDF (`core/document_parser.py` — detects math symbols / corrupted chars via PyMuPDF bbox extraction; stores formula images in `storage/temp/formulas/`)
- [x] Per-section translation queue (`tasks/celery_app.py` — `translate_section_task` queued individually per box; skips already-translated sections)
- [x] Document-level translate now queues individual section tasks instead of sequential loop (`tasks/celery_app.py` — `translate_document_task` submits `translate_section_task` to `translation` queue for each untranslated section)
- [x] Celery task routing by queue (`tasks/celery_app.py` — `translation`, `parse`, `crawl`, `export` queues)
- [x] WorkerNode model + settings API (`models/__init__.py` — `WorkerNode`; `api/workers.py` — list / toggle / update workers)
- [x] Added 4 extra Celery worker containers (`docker-compose.yml` — `worker-1` through `worker-4`, all consume multi-queue)
- [x] Storage file serving endpoint (`api/storage.py` — `GET /storage/file?path=...` for formula images)
- [x] Fix TOC lines mistaken as document sections (`core/document_parser.py` — added `_is_toc_line` helper; `_detect_heading` rejects TOC entries; `_split_markdown_by_headings` collects consecutive TOC lines into a single "toc" section)
- [x] Large document performance optimization (`frontend/src/pages/DocumentReader.tsx` — IntersectionObserver lazy content rendering; disable motion animations for >100 sections; sidebar shows headings-only with search + scroll-to)
- [x] Worker management UI in Settings (`frontend/src/pages/SettingsPage.tsx` — list workers, toggle active/inactive, adjust concurrency)
- [x] TOC merging with heading (`core/document_parser.py` — `_is_toc_heading` detects "Contents"/"Table of Contents"; merges heading + TOC entries into one box)
- [x] Page number removal from extracted text (`core/document_parser.py` — `_clean_extracted_text` strips standalone page numbers and 3+ digit inline page numbers)
- [x] Heading regex fixed to reject continued sentences (`_detect_heading` checks that flat number prefixes like "7" must be followed by an uppercase title; "7 and 9..." is rejected)
- [x] Page-break sentence joining (`core/document_parser.py` — `_join_broken_lines` merges lines split across page boundaries: open-delimiter continuations, hyphenated word breaks, mid-sentence breaks)
- [x] Replaced pymupdf4llm with marker-pdf for PDF Markdown extraction (`core/document_parser.py` — `parse_pdf` now uses `marker.converters.pdf.PdfConverter` as primary; PyMuPDF remains as fallback + formula image extraction)
- [x] Extract PDF built-in TOC via marker metadata or PyMuPDF outline (`core/document_parser.py` — `extract_pdf_toc` + `_filter_toc_entries` removes preamble entries like "Contents", "Table of Contents", "Preface", etc.)
- [x] Store document TOC in DB (`models/__init__.py` — `Document.toc_json`; `schemas/__init__.py` — `DocumentResponse.toc_json`; `database.py` — dev migration for `toc_json` column)
- [x] Map TOC entries to parsed sections in Celery task (`tasks/celery_app.py` — `parse_document_task` calls `extract_pdf_toc` and `_map_toc_to_sections` for PDFs)
- [x] Fix `parse_document_task` setting status to `uploaded` instead of `completed` (`tasks/celery_app.py` — line 122 was `doc.status = "uploaded"`, corrected to `"completed"`)
- [x] Fix `page_count` always 0 for large PDFs (`tasks/celery_app.py` — extract actual page count from PDF via `fitz.open()` before section iteration)
- [x] Fix null bytes (`0x00`) in extracted text causing PostgreSQL `CharacterNotInRepertoireError` (`core/document_parser.py` — `_clean_extracted_text`, `_ocr_pdf_pages`, `parse_docx` now strip `\x00` from all `content_original`)
- [x] Large PDF fallback to skip marker-pdf (`core/document_parser.py` — `_should_use_marker` skips marker for PDFs > 100 pages or > 5 MB to avoid OOM / multi-hour CPU hangs; PyMuPDF fallback used instead)
- [x] Temporarily disabled marker model pre-download in Dockerfile to speed up builds (models download on first use for small PDFs)
- [x] **GPU compatibility major fix** — switched backend base image from `python:3.11-slim` to `nvidia/cuda:12.6.3-cudnn-runtime-ubuntu22.04` (`backend/Dockerfile`)
- [x] Added GPU device reservations to all ML-heavy services (`docker-compose.yml` — `backend`, `worker`, `worker-1` through `worker-4` now have `deploy.resources.reservations.devices` with `driver: nvidia`, `count: all`, `capabilities: [gpu]`)
- [x] Set `NVIDIA_VISIBLE_DEVICES=all` and `NVIDIA_DRIVER_CAPABILITIES=compute,utility` in all GPU service environments
- [x] PyTorch 2.11.0+cu130 now detects both RTX 5060 Ti GPUs inside containers (verified via `torch.cuda.is_available()` and `nvidia-smi`)
- [x] marker-pdf, EasyOCR, and pix2tex now automatically use GPU acceleration when available (PyTorch-based libraries auto-detect CUDA)
- [x] **marker-pdf GPU primary parser** — replaced PyMuPDF as primary PDF parser with marker-pdf GPU (`core/document_parser.py` — `_parse_with_marker` uses `PdfConverter` + `MarkdownRenderer`; `disable_ocr=True` for fast text-based PDF processing; model dict cached globally; PyMuPDF kept as fallback)
- [x] marker-pdf Markdown splitting by ATX headings (`core/document_parser.py` — `_split_marker_markdown` splits `#`/`##`/`###` headings into sections; `_build_toc_from_metadata` extracts TOC from marker metadata)
- [x] Re-parse existing documents with marker-pdf to verify section quality (606-page textbook: 400 clean sections vs 3156 PyMuPDF sections; formulas as `$$...$$` LaTeX; proper heading hierarchy)
- [x] Fix Celery worker child-process cache issue — `docker cp` + `pycache` clear is insufficient; full `docker restart` required for prefork pool workers to reload code
- [x] Fix marker-pdf `daemonic processes are not allowed to have children` error in Celery workers (`core/document_parser.py` — added `pdftext_workers=1` to `PdfConverter` config; prevents `pdftext` from spawning ProcessPoolExecutor inside Celery ForkPoolWorker)
- [x] Fix `celery_app.py` import error after removing `extract_pdf_toc`/`_map_toc_to_sections` from `document_parser.py` (copied updated `celery_app.py` to all containers)
- [x] **Fix rendering artifacts — preserve HTML `<sup>`/`<sub>` tags** (`core/document_parser.py` — removed `_convert_html_math_to_latex()` and `_fix_broken_display_math()`; tags now preserved for frontend rendering via `rehype-raw`)
- [x] Clean table pipe artifacts from marker-pdf output (`core/document_parser.py` — `_clean_table_buffer` drops TOC tables, converts regular tables to readable text; `_clean_inline_pipes` removes stray `|` from equations)
- [x] Fix heading depth — only split on `#`/`##`, merge `###+` into parent section (`_split_marker_markdown` regex changed from `#{1,6}` to `#{1,2}`; prevents orphan subsections like "Wi-Fi Systems")
- [x] Fix `\$$` broken equation artifact (`core/document_parser.py` — `re.sub(r'\\\$\$', '$$', text)`)
- [x] Fix empty table artifacts from marker-pdf (`core/document_parser.py` — `_clean_table_buffer` returns `[]` for TOC tables with >3 page-number rows)
- [x] Frontend `rehype-raw` integration (`frontend/package.json` — added `rehype-raw@^7.0.0`; `BilingualView.tsx` — replaced `MathContent` with `HtmlContent` using `rehypePlugins={[rehypeRaw]}`; added custom `sup`/`sub`/`i`/`b`/`math` components)
- [x] Frontend removed `preprocessContent` line stripping (`BilingualView.tsx` — deleted function; was causing line-split artifacts on inline math)
- [x] Tested HTML renderer (`HTMLRenderer` with `extract_images=True`) — excellent quality but **~3-4 hours for 606 pages** vs ~16 min for Markdown renderer; abandoned for speed
- [x] Full re-parse verified: 185 sections, 5,824 `<sup>` tags preserved, 2,700 display math blocks, 0 HTML entity leaks, 0 TOC sections
- [x] **Fix table false positives** — non-table paragraphs with `|` no longer wrapped in `[Table]` (`_clean_table_buffer` now requires a separator row `|---|---|` to treat buffer as real table)
- [x] **Fix list formatting** — orphaned `(a)`, `(b)`, `(c)` items without bullets now get `- ` prefix (`_clean_marker_content` regex `^\s*\([a-e]\)\s+` → `- (\2)`)
- [x] **Fix gamma macron** — `γ¯` (U+03B3 + U+00AF) converted to `\(\bar{\gamma}\)` for proper KaTeX rendering
- [x] Database migration applied: 29 sections fixed for table/list/gamma issues
- [ ] DOCX exporter not yet implemented (can be added later)
- [ ] Embedding generation for semantic search needs dedicated model integration
- [ ] pix2tex integration needs actual model loading
- [ ] JS hooks need testing with real encrypted sites
- [ ] Title-to-URL search needs search engine integration
- [ ] Alembic migrations need to be generated
- [ ] Full integration testing
