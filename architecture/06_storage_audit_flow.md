# Storage Audit Flow Architecture

## Overview
Storage monitoring tracks all stored entities, calculates usage, identifies orphans, and provides cleanup tools.

## Entities Tracked
- Documents (uploaded files)
- Crawls (crawled content)
- Exports (generated exports)
- Temp files (OCR, processing)
- Task artifacts (logs, results)

## Audit Process

### Automatic Audit (Celery Beat)
Runs daily at 02:00 UTC:
1. Scan `storage/` directory recursively
2. For each file, match to database record
3. Calculate per-project totals
4. Identify orphaned files (no DB reference)
5. Create StorageAudit record
6. Auto-cleanup:
   - Temp files older than 7 days → delete
   - Failed task artifacts older than 30 days → delete
   - Orphaned files older than 1 day → delete

### Manual Audit
User triggers via UI:
1. POST /api/v1/storage/audit
2. Immediate audit task queued
3. Results returned in GET /api/v1/storage/audit

## Storage Audit Model
```
StorageAudit:
  id: UUID
  entity_type: enum [document, crawl, export, temp, artifact]
  entity_id: UUID (nullable)
  project_id: UUID (nullable)
  file_path: string
  size_bytes: bigint
  created_at: datetime
  audited_at: datetime
```

## API Endpoints
- GET /api/v1/storage/audit - List audit records
- GET /api/v1/storage/summary - Total usage breakdown
- GET /api/v1/storage/projects/{id}/usage - Per-project usage
- POST /api/v1/storage/cleanup - Trigger cleanup
- DELETE /api/v1/storage/orphans - Delete orphaned files

## UI Components
- `StorageManager` page
- Pie chart: usage by entity type
- Table: largest files
- Cleanup button with confirmation
- Orphaned files list with delete action
