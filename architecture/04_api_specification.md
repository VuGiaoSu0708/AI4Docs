# AI4Docs API Specification

> Base URL: `http://localhost:8000/api/v1`
> All responses are JSON unless otherwise noted.
> SSE endpoints return `text/event-stream`.

---

## Projects

### `GET /projects`
List all projects.

**Response:**
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "description": "string",
      "created_at": "2026-05-02T10:00:00Z",
      "updated_at": "2026-05-02T10:00:00Z",
      "document_count": 5,
      "total_size_bytes": 10485760
    }
  ],
  "total": 10
}
```

### `POST /projects`
Create a new project.

**Body:**
```json
{
  "name": "string (required, max 255)",
  "description": "string (optional)"
}
```

**Response:** `201 Created` → Project object

### `GET /projects/{id}`
Get project details.

### `PUT /projects/{id}`
Update project.

**Body:** Same as POST, fields optional.

### `DELETE /projects/{id}`
Delete project and all associated documents.

**Response:** `204 No Content`

---

## Documents

### `POST /documents/upload`
Upload a document file.

**Content-Type:** `multipart/form-data`

**Fields:**
- `file` (required): PDF, DOCX, TXT, or MD
- `project_id` (required): UUID of project
- `language` (optional): Source language code, auto-detected if omitted

**Response:**
```json
{
  "id": "uuid",
  "filename": "document.pdf",
  "status": "processing",
  "task_id": "uuid"
}
```

### `GET /documents`
List documents.

**Query Params:**
- `project_id` (optional): Filter by project
- `status` (optional): uploaded | processing | translated | failed
- `page` (default: 1)
- `page_size` (default: 20)

**Response:** Paginated list of Document objects.

### `GET /documents/{id}`
Get document details.

**Response:**
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "filename": "document.pdf",
  "file_type": "pdf",
  "file_size": 1048576,
  "page_count": 100,
  "status": "translated",
  "language": "en",
  "created_at": "2026-05-02T10:00:00Z",
  "section_count": 250
}
```

### `DELETE /documents/{id}`
Delete document and all sections.

**Response:** `204 No Content`

### `GET /documents/{id}/download`
Download original file.

**Response:** File stream with `Content-Disposition: attachment`.

---

## Sections

### `GET /documents/{id}/sections`
Get all sections of a document.

**Query Params:**
- `language` (optional): `original` or `translated` (default: both)

**Response:**
```json
{
  "items": [
    {
      "id": "uuid",
      "document_id": "uuid",
      "section_order": 1,
      "page_number": 1,
      "section_type": "text",
      "content_original": "English text...",
      "content_translated": "Vietnamese text...",
      "latex": null,
      "metadata": {}
    }
  ],
  "total": 250
}
```

### `GET /sections/{id}`
Get single section.

---

## Translation

### `POST /documents/{id}/translate`
Queue translation for a document.

**Body:**
```json
{
  "target_language": "vi (required)",
  "llm_config_id": "uuid (optional, defaults to High rank config)"
}
```

**Response:**
```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "Translation queued"
}
```

---

## Crawler

### `POST /crawler/jobs`
Start a crawl job.

**Body (URL mode):**
```json
{
  "project_id": "uuid (required)",
  "url": "https://example.com (required if title not provided)",
  "title": "string (optional, for title search)",
  "use_js_hooks": false,
  "hook_script": "string (optional, JavaScript hook code)",
  "auto_translate": false,
  "target_language": "vi (optional)"
}
```

**Response:**
```json
{
  "task_id": "uuid",
  "crawl_job_id": "uuid",
  "status": "pending"
}
```

### `GET /crawler/jobs/{id}`
Get crawl job status and results.

**Response:**
```json
{
  "id": "uuid",
  "task_id": "uuid",
  "url": "https://example.com",
  "status": "running",
  "pages_crawled": 5,
  "pages_total": 10,
  "content_extracted": "Markdown content...",
  "document_id": "uuid (when complete)",
  "error_message": null
}
```

---

## Agents

### `POST /agents/research`
Research highlighted text on the web.

**Body:**
```json
{
  "document_id": "uuid",
  "section_id": "uuid",
  "selected_text": "string (required)",
  "context": "string (optional, surrounding text)"
}
```

**Response:**
```json
{
  "id": "uuid",
  "action_type": "research",
  "selected_text": "...",
  "result": "Synthesized answer...",
  "sources": [
    {"url": "...", "title": "...", "snippet": "..."}
  ],
  "created_at": "2026-05-02T10:00:00Z"
}
```

### `POST /agents/summarize`
Summarize selected text with formula preservation.

**Body:** Same as research.

**Response:** Same structure, action_type = "summarize".

### `POST /agents/formula`
Explain a formula.

**Body:** Same as research. `selected_text` should contain formula.

**Response:**
```json
{
  "id": "uuid",
  "action_type": "formula",
  "selected_text": "...",
  "latex": "E = mc^2",
  "result": "Explanation of each variable...",
  "created_at": "2026-05-02T10:00:00Z"
}
```

### `POST /agents/ask`
Ask a custom question about selected text.

**Body:**
```json
{
  "document_id": "uuid",
  "section_id": "uuid",
  "selected_text": "string",
  "question": "string (required)"
}
```

**Response:** Same structure as research.

### `POST /agents/search/semantic`
Semantic search across document sections.

**Body:**
```json
{
  "query": "string (required)",
  "document_id": "uuid (optional, limit to document)",
  "limit": 10
}
```

**Response:**
```json
{
  "results": [
    {
      "section_id": "uuid",
      "document_id": "uuid",
      "section_order": 5,
      "content": "...",
      "similarity": 0.92
    }
  ]
}
```

### `POST /agents/search/keyword`
Keyword search across document sections.

**Body:** Same as semantic search.

**Response:** Same structure with `rank` instead of `similarity`.

---

## Tasks

### `GET /tasks`
List tasks with filtering.

**Query Params:**
- `project_id` (optional)
- `task_type` (optional): translate | crawl | export | extract | ocr
- `status` (optional): pending | running | completed | failed | cancelled
- `page`, `page_size`

**Response:** Paginated list of Task objects.

### `GET /tasks/{id}`
Get task details.

**Response:**
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "task_type": "translate",
  "status": "running",
  "progress_percent": 45,
  "current_step": 45,
  "total_steps": 100,
  "estimated_completion": "2026-05-02T11:00:00Z",
  "result": {"document_id": "uuid"},
  "error_message": null,
  "created_at": "2026-05-02T10:00:00Z",
  "started_at": "2026-05-02T10:05:00Z",
  "completed_at": null
}
```

### `GET /tasks/{id}/progress`
**SSE Endpoint.** Subscribe to real-time progress updates.

**Events:**
```
event: progress
data: {"progress_percent": 45, "current_step": 45, "total_steps": 100, "message": "Translating section 45/100"}

event: complete
data: {"status": "completed", "result": {...}}

event: error
data: {"status": "failed", "error_message": "..."}
```

### `DELETE /tasks/{id}`
Cancel a running task.

**Response:** `200 OK` → `{"status": "cancelled"}`

---

## Export

### `POST /documents/{id}/export`
Queue document export.

**Body:**
```json
{
  "format": "pdf (required)",
  "mode": "bilingual (required)",
  "target_language": "vi (optional)"
}
```

`format`: pdf | txt | md | docx
`mode`: original | translated | bilingual

**Response:**
```json
{
  "task_id": "uuid",
  "status": "pending"
}
```

### `GET /exports/{task_id}/download`
Download exported file when task completes.

**Response:** File stream.

---

## Storage

### `GET /storage/audit`
List storage audit records.

**Query Params:** `entity_type`, `project_id`, `page`, `page_size`

**Response:** Paginated list of StorageAudit objects.

### `GET /storage/summary`
Get total storage usage breakdown.

**Response:**
```json
{
  "total_bytes": 1073741824,
  "total_human": "1.0 GB",
  "by_type": {
    "document": 536870912,
    "crawl": 268435456,
    "export": 134217728,
    "temp": 134217728
  },
  "by_project": [
    {"project_id": "uuid", "project_name": "...", "size_bytes": 536870912}
  ],
  "orphaned_bytes": 10485760
}
```

### `POST /storage/cleanup`
Trigger storage cleanup.

**Body:**
```json
{
  "delete_temp_older_than_days": 7,
  "delete_failed_tasks_older_than_days": 30,
  "delete_orphans": true
}
```

**Response:**
```json
{
  "deleted_files": 15,
  "freed_bytes": 104857600
}
```

---

## LLM Configs

### `GET /llm-configs`
List all LLM configurations.

**Response:**
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "Gemma 4 31B",
      "provider_type": "openai",
      "base_url": "http://localhost:8080/v1",
      "api_key": "***",
      "model_name": "gemma4:31b-cloud",
      "rank": "high",
      "is_active": true,
      "is_default": true
    }
  ]
}
```

### `POST /llm-configs`
Create LLM configuration.

**Body:**
```json
{
  "name": "string (required)",
  "provider_type": "openai | ollama | custom (required)",
  "base_url": "string (required)",
  "api_key": "string (optional)",
  "model_name": "string (required)",
  "rank": "high | medium | low (required)",
  "is_active": true,
  "is_default": false
}
```

### `PUT /llm-configs/{id}`
Update configuration.

### `DELETE /llm-configs/{id}`
Delete configuration (cannot delete if only one exists).

### `POST /llm-configs/{id}/test`
Test connection to LLM.

**Response:**
```json
{
  "success": true,
  "latency_ms": 1200,
  "model_info": "..."
}
```

---

## Highlights

### `GET /documents/{id}/highlights`
List highlights for a document.

**Response:**
```json
{
  "items": [
    {
      "id": "uuid",
      "section_id": "uuid",
      "selected_text": "...",
      "action_type": "research",
      "result": "...",
      "created_at": "2026-05-02T10:00:00Z"
    }
  ]
}
```

### `DELETE /highlights/{id}`
Delete a highlight.

---

## Error Responses

All errors follow this structure:

```json
{
  "detail": "Human-readable error message",
  "code": "ERROR_CODE",
  "timestamp": "2026-05-02T10:00:00Z"
}
```

Common status codes:
- `400` Bad Request
- `404` Not Found
- `422` Validation Error
- `500` Internal Server Error
- `503` Service Unavailable (LLM/Crawler down)
