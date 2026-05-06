# AI4Docs

A localhost-only document processing and AI agent platform. Parse, translate, search, and analyze documents with OCR, LLM-powered agents, and semantic search.

## Features

- **Document Processing** — Parse PDF, DOCX, TXT, and Markdown files with heading-aware section extraction
- **OCR** — Dual-engine OCR with RapidOCR (primary) and EasyOCR (fallback) for scanned documents
- **Translation** — LLM-powered translation with per-section queueing and bilingual side-by-side view
- **Web Crawling** — Crawl4AI integration with JS hook support for encrypted/protected content
- **AI Agents** — Research, summarize, formula explanation, and Q&A agents on selected text
- **Semantic Search** — Vector-based search using pgvector embeddings
- **Export** — PDF, TXT, and Markdown export with bilingual mode support
- **LaTeX Rendering** — KaTeX-powered formula rendering for extracted equations

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.11, FastAPI, Celery, SQLAlchemy 2.0, Pydantic v2 |
| Frontend | React 19, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query |
| Database | PostgreSQL 16 + pgvector |
| Queue | Celery + Redis |
| OCR | RapidOCR, EasyOCR, pix2tex |
| Crawler | Crawl4AI |
| Infra | Docker Compose, Nginx |

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with WSL2 backend
- [NVIDIA GPU](https://www.nvidia.com/) with CUDA drivers (for GPU-accelerated OCR and LLM)
- [Ollama](https://ollama.com/) running on the host machine (for local LLM inference)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/AI4Docs.git
cd AI4Docs
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` to match your setup. Key variables:

```env
# Database (uses Docker service name by default)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/ai4docs

# LLM — point to your Ollama instance
DEFAULT_HIGH_LLM_URL=http://host.docker.internal:11434/v1
DEFAULT_HIGH_LLM_MODEL=gemma4:31b-cloud
DEFAULT_HIGH_LLM_KEY=

# OCR
OCR_PRIMARY=rapidocr
OCR_FALLBACK=easyocr
OCR_CONFIDENCE_THRESHOLD=0.7
```

### 3. Start Ollama (Windows)

```powershell
$env:OLLAMA_HOST="0.0.0.0"
ollama serve
```

> `OLLAMA_HOST=0.0.0.0` is required so Docker containers can reach Ollama via `host.docker.internal`.

### 4. Launch all services

```bash
docker compose up --build -d
```

First build may take 15–30 minutes due to ML dependencies (PyTorch, EasyOCR, marker-pdf).

### 5. Verify services

```bash
docker compose ps
docker compose logs -f backend
```

## Usage

| URL | Service |
|-----|---------|
| http://localhost:3000 | React UI |
| http://localhost:8000 | FastAPI (API docs at `/docs`) |
| http://localhost:11235 | Crawl4AI |

## Project Structure

```
AI4Docs/
  backend/
    app/
      api/          # FastAPI route handlers
      core/         # Business logic (LLM router, OCR, agents, search, export)
      models/       # SQLAlchemy ORM models
      schemas/      # Pydantic request/response schemas
      tasks/        # Celery tasks
    alembic/        # Database migrations
    init/           # DB init scripts (pgvector extension)
  frontend/
    src/
      components/   # UI, layout, and shared components
      hooks/        # Custom React hooks
      lib/          # Utilities, animations, design tokens
      pages/        # Route pages
      services/     # API client
      types/        # TypeScript type definitions
  architecture/     # System design docs and diagrams
  storage/          # Document storage (Docker volume mount)
```

## Docker Services

| Service | Port | Purpose |
|---------|------|---------|
| frontend | 3000 | Nginx serving React build |
| backend | 8000 | FastAPI + Uvicorn |
| worker | — | Celery workers (x5, GPU-enabled) |
| scheduler | — | Celery Beat (periodic tasks) |
| postgres | 5432 | PostgreSQL 16 + pgvector |
| redis | 6379 | Celery broker + cache |
| crawl4ai | 11235 | Web crawler service |

## Rebuilding After Changes

```bash
docker system prune -f
docker compose down && docker compose up --build -d
docker compose ps && docker compose logs -f backend
```

## Known Limitations

- No authentication — designed for localhost use only
- Ollama must run on the host machine (not inside Docker)
- Large PDFs (>100 pages, >5MB) fall back from marker-pdf to PyMuPDF to avoid OOM
- Semantic search requires embedding model integration (currently falls back to keyword search)

## License

[MIT](LICENSE)
