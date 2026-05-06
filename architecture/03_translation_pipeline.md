# Translation Pipeline Architecture

## Overview
The translation pipeline translates document sections in reading order (not line-by-line parallel). It preserves the document's logical structure: paragraphs, tables, formulas, and images remain in their original sequence.

## Section Types
- `text`: Plain text paragraphs
- `table`: Tabular data (preserved as Markdown tables)
- `formula`: Mathematical formulas (preserved as LaTeX, explained separately)
- `image`: Images with captions
- `heading`: Section headings

## Pipeline Stages

### Stage 1: Document Parsing
Input: Raw PDF / DOCX / TXT / MD
Output: List of DocumentSection objects
Process:
- pdfplumber / PyMuPDF extracts text blocks with bounding boxes
- Detect tables via layout analysis
- Detect formulas via bbox aspect ratio + OCR confidence
- Extract images with captions
- Assign sequential `section_order` (1, 2, 3, ...)

### Stage 2: Formula Extraction (Parallel)
For each formula section:
- Crop image from PDF
- pix2tex generates LaTeX
- Store LaTeX in `content_original` and `metadata_json`
- Do NOT translate LaTeX

### Stage 3: OCR for Scanned Content
If document has low text confidence:
- RapidOCR extracts text from each page
- If confidence < 0.7, fallback to EasyOCR
- Replace text sections with OCR results
- Store OCR confidence in metadata

### Stage 4: Translation Queue
- Celery task iterates sections in `section_order`
- For each section, call LLM with context:
  - Previous 2 sections (for context)
  - Current section text
  - Instruction: "Translate to {target_language}. Preserve formatting. Do not translate LaTeX formulas."
- Store result in `content_translated`

### Stage 5: Progress Tracking
- After each section, update Task.progress_percent
- Publish to Redis channel: `task:{task_id}:progress`
- Frontend subscribes to SSE endpoint for live updates

### Stage 6: Completion
- All sections translated → Task.status = completed
- Document.status = translated
- Generate embeddings for translated content

## Error Handling
- If LLM call fails: retry 3x with exponential backoff
- If section fails: mark section status = failed, continue with others
- Failed sections logged in Task.error_message

## Performance
- Sections translated sequentially to maintain context
- Each section is independent LLM call
- Batch size: 1 section per call (to preserve quality)
- Estimated throughput: ~30-60 seconds per section (depends on LLM)
