# AI4Docs Project Rules

## Project Overview
AI4Docs is a localhost-only document processing and agent platform with no authentication.

## Technology Stack
- Backend: Python 3.11, FastAPI, Celery, SQLAlchemy, PostgreSQL 16 + pgvector, Redis
- Frontend: React 19, Vite, TypeScript, Tailwind CSS, shadcn/ui
- Infrastructure: Docker Compose
- OCR: RapidOCR (primary), EasyOCR (fallback), pix2tex (formula LaTeX)
- Crawler: Crawl4AI (self-hosted)
- LLM Routing: High (gemma4:31b-cloud), Medium (gemma4:e4b), Low (gemma3:4b-cloud)

## Ports
- React UI: 3000
- FastAPI: 8000
- Crawl4AI: 11235
- PostgreSQL: 5432
- Redis: 6379

## Coding Standards

### Python (Backend)
- Use type hints everywhere
- Use async/await for I/O operations
- Follow PEP 8
- Use pydantic v2 for all schemas
- Use SQLAlchemy 2.0 style (select(), session.get())
- Use dependency injection in FastAPI routers
- Always use try/except with structured error logging
- All functions must have docstrings

### TypeScript (Frontend)
- Strict TypeScript mode
- Use functional components with hooks
- Use Zod or runtime validation for API responses
- Tailwind for styling, shadcn/ui for base components
- Absolute imports from `@/` path alias
- No `any` types without explicit comment explaining why

### File Naming
- Python: snake_case
- TypeScript/React: PascalCase for components, camelCase for utils
- Directories: lowercase with hyphens

### Error Handling
- Backend: Return structured JSON errors {detail, code, message}
- Frontend: Show toast notifications for errors; log to console in dev only
- Never expose stack traces in production responses

### Database
- Use UUID primary keys (uuid7 preferred)
- Use snake_case for table/column names
- Always include created_at, updated_at
- Migrations with Alembic

### API Design
- RESTful conventions
- /api/v1/ prefix for all endpoints
- Use query params for filtering, pagination
- SSE for real-time task progress at /api/v1/tasks/{id}/progress

### Docker
- Multi-stage builds where possible
- Use .dockerignore
- Environment variables via .env file
- Named volumes for persistence

### Docker Recomposition (After Code Changes)
Whenever backend/frontend code changes that affect running containers:
1. **Clear old build cache** (if disk/memory is low or to avoid stale layer issues):
   ```powershell
   docker system prune -f
   ```
2. **Rebuild and restart all services** from the project root:
   ```powershell
   docker compose down
   docker compose up --build -d
   ```
   > **Note:** First build may take 15–30 minutes due to heavy ML dependencies (PyTorch, EasyOCR, Transformers, ONNXRuntime). Subsequent builds are faster if layer cache is preserved.
3. **Verify all services are healthy**:
   ```powershell
   docker compose ps
   docker compose logs -f backend
   ```

### Git / Changelog
- Do not run git commands unless explicitly asked
- Update PROGRESS_BACKEND.md and PROGRESS_FRONTEND.md after completing each subtask
- Logs folder: logs/YYYY-MM-DD_SEQ.md (SEQ = 001, 002 per session)

## Key Constraints
- No authentication (localhost only)
- No external API keys hardcoded (use .env)
- Support Vietnamese OCR and translation
- Preserve document reading order, not line-by-line
- Formulas: extract as images + generate LaTeX + LLM explanation
