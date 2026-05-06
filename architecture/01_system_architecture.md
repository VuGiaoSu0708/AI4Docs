# AI4Docs System Architecture

## Overview
AI4Docs is a localhost document processing and agent platform built with FastAPI, React, PostgreSQL, Redis, Celery, and Crawl4AI. It processes documents (PDF, DOCX, TXT, MD), translates them by section order, provides highlight-based agents, web crawling, and export capabilities.

## Core Services

### Frontend (React 19 + Vite)
- Serves the user interface at `http://localhost:3000`
- Communicates with backend via REST API and SSE
- No authentication required (localhost only)

### Backend (FastAPI)
- Main API server at `http://localhost:8000`
- Handles document upload, parsing, translation, crawling, agents, storage
- Offloads long-running tasks to Celery workers
- Streams progress via Server-Sent Events (SSE)

### Celery Worker
- Processes background tasks: translation, crawling, OCR, export
- Reports progress to Redis
- Scalable via Docker Compose `--scale worker=N`

### Celery Beat
- Scheduled tasks: storage cleanup, audit reports
- Runs periodic maintenance

### PostgreSQL 16 + pgvector
- Stores projects, documents, sections, tasks, highlights, LLM configs
- pgvector extension enables semantic search over document sections
- Full-text search via PostgreSQL tsvector

### Redis
- Celery message broker
- Task state caching
- Progress tracking pub/sub

### Crawl4AI
- Self-hosted web crawler at `http://localhost:11235`
- Extracts LLM-ready Markdown from web pages
- Supports JS hooks, anti-bot, proxy escalation
- Used by research agent and crawler import feature

### File Storage (Docker Volume)
- `/app/storage/documents` - Uploaded files
- `/app/storage/crawls` - Crawled content
- `/app/storage/exports` - Generated exports
- `/app/storage/temp` - OCR and processing temp files

## Data Flow

### Document Ingestion
User uploads file → FastAPI receives → saves to storage → parses into sections → stores in PostgreSQL → returns document ID

### Translation Pipeline
User requests translation → Celery task created → worker processes sections in order → translates each section via LLM → stores translated content → updates progress → marks complete

### Highlight Agent Flow
User highlights text in reader → frontend captures text + context → POST to /api/v1/agents/{action} → backend routes to agent → agent uses Crawl4AI (research) or LLM (summarize/formula) → returns result → displayed in side panel

### Crawler Import
User submits URL/title → Celery crawl task → Crawl4AI with JS hooks → extracts content → stores as document → optionally translates

## Security & Constraints
- No authentication (localhost only)
- CORS configured for localhost:3000
- No external API keys in code (env vars only)
- File size limits enforced

## Scalability
- Workers scale horizontally
- PostgreSQL handles concurrent reads/writes
- Redis prevents task duplication
- Crawl4AI can be proxied for distributed crawling
