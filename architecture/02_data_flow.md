# AI4Docs Data Flow Documentation

## Document Ingestion Flow
```
User (React)
  │ POST /api/v1/documents/upload (multipart/form-data)
  ▼
FastAPI Backend
  │ 1. Validate file type (pdf, docx, txt, md)
  │ 2. Save to storage/documents/{uuid}.{ext}
  │ 3. Create Document record (status: processing)
  │ 4. Trigger Celery task: parse_document
  ▼
Celery Worker
  │ 1. Parse file into ordered sections
  │ 2. Extract text, tables, formulas, images
  │ 3. For formulas: generate LaTeX via pix2tex
  │ 4. For scanned PDFs: OCR via RapidOCR / EasyOCR
  │ 5. Create DocumentSection records
  │ 6. Generate embeddings for semantic search
  │ 7. Update Document status: uploaded
  ▼
PostgreSQL
  │ Stores Document + DocumentSection + embedding vectors
```

## Translation Flow
```
User (React)
  │ POST /api/v1/documents/{id}/translate
  │ Body: {target_language: "vi", llm_config_id?}
  ▼
FastAPI Backend
  │ 1. Validate document exists
  │ 2. Create Task record (type: translate, status: pending)
  │ 3. Queue Celery task: translate_document
  ▼
Celery Worker
  │ 1. Update Task status: running
  │ 2. Fetch all DocumentSections ordered by section_order
  │ 3. For each section:
  │    a. Send to LLM (High rank) with translation prompt
  │    b. Preserve formulas (do not translate LaTeX)
  │    c. Store translated content
  │    d. Update progress: current / total
  │    e. Publish progress to Redis
  │ 4. Update Task status: completed
  ▼
PostgreSQL + Redis
  │ Stores translated sections + task state
```

## Highlight Agent Flow
```
User (React)
  │ 1. Select/highlight text in DocumentReader
  │ 2. Floating toolbar appears
  │ 3. User clicks action (research / summarize / formula / search)
  ▼
React Frontend
  │ POST /api/v1/agents/{action}
  │ Body: {document_id, section_id, selected_text, context?}
  ▼
FastAPI Backend
  │ Route to appropriate agent:
  │ - research: Crawl4AI search + LLM synthesis (High rank)
  │ - summarize: LLM summarize with formula preservation (Med rank)
  │ - formula: Extract LaTeX + LLM explain variables (High rank)
  │ - semantic_search: pgvector similarity search
  │ - keyword_search: PostgreSQL full-text search
  ▼
Agent Processing
  │ Research: Crawl4AI → search web → extract content → LLM synthesize
  │ Summarize: LLM with instruction "preserve formulas, explain them separately"
  │ Formula: pix2tex extract + LLM explain each variable
  │ Search: Query pgvector or tsvector → return top-k sections
  ▼
FastAPI Backend
  │ Store result in Highlight record
  │ Return result + sources
  ▼
React Frontend
  │ Display AgentResultPanel with tabs (Result / Sources / Related)
```

## Crawler Import Flow
```
User (React)
  │ POST /api/v1/crawler/jobs
  │ Body: {url?, title?, project_id, use_js_hooks?, hook_script?}
  ▼
FastAPI Backend
  │ 1. Validate project exists
  │ 2. Create Task (type: crawl, status: pending)
  │ 3. Create CrawlJob record
  │ 4. Queue Celery task: crawl_content
  ▼
Celery Worker
  │ 1. Update Task status: running
  │ 2. If title provided (no URL):
  │    a. Search for title via Crawl4AI / search engine
  │    b. Identify best matching URL
  │ 3. Configure Crawl4AI with JS hooks if provided
  │ 4. Execute crawl with anti-bot, proxy, screenshot fallback
  │ 5. If text encrypted/obfuscated:
  │    a. Attempt JS hook interception
  │    b. Fallback: screenshot → OCR (RapidOCR / EasyOCR)
  │ 6. Extract Markdown content
  │ 7. Save to storage/crawls/{job_id}/
  │ 8. Create Document from crawled content
  │ 9. Optionally trigger translation
  │ 10. Update Task status: completed
  ▼
PostgreSQL + File Storage
  │ Stores CrawlJob + Document + crawled files
```

## Export Flow
```
User (React)
  │ POST /api/v1/documents/{id}/export
  │ Body: {format: "pdf", mode: "bilingual"}  // mode: original | translated | bilingual
  ▼
FastAPI Backend
  │ 1. Validate document + sections exist
  │ 2. Create Task (type: export, status: pending)
  │ 3. Queue Celery task: export_document
  ▼
Celery Worker
  │ 1. Fetch sections based on mode
  │ 2. For PDF: reportlab / weasyprint generation
  │ 3. For TXT: plain text concatenation
  │ 4. For MD: Markdown with frontmatter
  │ 5. For DOCX: python-docx generation
  │ 6. Save to storage/exports/{task_id}.{ext}
  │ 7. Update Task status: completed with file_path
  ▼
User (React)
  │ GET /api/v1/tasks/{task_id}
  │ Download link provided when complete
```

## Storage Audit Flow
```
Celery Beat (daily)
  │ Trigger: storage_audit_task
  ▼
Celery Worker
  │ 1. Scan all entities: documents, crawls, exports, temp
  │ 2. Calculate size per project
  │ 3. Identify orphaned files
  │ 4. Create StorageAudit records
  │ 5. Clean up temp files older than 7 days
  │ 6. Clean up failed tasks older than 30 days
  ▼
PostgreSQL
  │ Stores audit records for UI display
```
