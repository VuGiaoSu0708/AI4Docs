# AI4Docs

> Guidelines for AI agents working on this project.

## Project Structure
- `backend/` - FastAPI + Celery + PostgreSQL + Redis
- `frontend/` - React 19 + Vite + TypeScript + Tailwind + shadcn/ui
- `architecture/` - ASCII diagrams + API specs + system docs
- `logs/` - Session changelogs
- `storage/` - Docker volume for documents, crawls, exports, temp

## Key Technologies
- **Backend**: Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, Celery, Redis, PostgreSQL 16 + pgvector
- **Frontend**: React 19, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Zustand
- **Infrastructure**: Docker Compose, Crawl4AI, RapidOCR, EasyOCR, pix2tex

## Development Rules
1. Use type hints everywhere (Python + TypeScript)
2. SQLAlchemy 2.0 style (select(), session.get())
3. Pydantic v2 for all schemas
4. shadcn/ui components in `components/ui/`
5. Absolute imports with `@/` path alias
6. Update `PROGRESS_BACKEND.md` and `PROGRESS_FRONTEND.md` after each subtask
7. Logs in `logs/YYYY-MM-DD_SEQ.md`

## Database Models
- UUID primary keys (uuid4)
- snake_case for tables/columns
- created_at, updated_at on all tables
- pgvector VECTOR(1536) for embeddings

## API Conventions
- `/api/v1/` prefix
- RESTful endpoints
- SSE for real-time progress at `/api/v1/tasks/{id}/progress`
- Return structured JSON errors

## LLM Routing
- **High**: gemma4:31b-cloud (translation, complex analysis, formula explanation)
- **Medium**: gemma4:e4b (summarization, research synthesis)
- **Low**: gemma3:4b-cloud (extraction, classification, search)

## OCR Strategy
1. RapidOCR (primary)
2. EasyOCR (fallback if confidence < 0.7)
3. pix2tex for formula LaTeX extraction

## Crawler Strategy (Encrypted Content)
1. JS hooks via Crawl4AI to intercept decrypted text
2. Screenshot + OCR fallback
3. Network interception for API responses

## Ports
- React UI: 3000
- FastAPI: 8000
- Crawl4AI: 11235
- PostgreSQL: 5432
- Redis: 6379
- Ollama (host): 11434

## Ollama on Windows Host (Docker Desktop)
When running Ollama natively on Windows and AI4Docs inside Docker Desktop:
1. Containers cannot reach `localhost:11434` because Docker Desktop runs in a VM.
2. Use `host.docker.internal:11434` from inside containers (already set in `docker-compose.yml`).
3. **Critical:** Start Ollama with `OLLAMA_HOST=0.0.0.0` so it binds to all interfaces, not just `127.0.0.1`:
   ```powershell
   $env:OLLAMA_HOST="0.0.0.0"
   ollama serve
   ```
4. The `docker-compose.yml` already overrides `DEFAULT_*_LLM_URL` to `http://host.docker.internal:11434/v1` for backend/worker/scheduler.

## No Authentication
This is a localhost-only app. No auth layer required.

## Docker Services
```
frontend -> Nginx serving React build (:3000)
backend -> FastAPI Uvicorn (:8000)
worker -> Celery worker (scales)
scheduler -> Celery beat
postgres -> PostgreSQL 16 + pgvector (:5432)
redis -> Redis (:6379)
crawl4ai -> Crawl4AI (:11235)
```
