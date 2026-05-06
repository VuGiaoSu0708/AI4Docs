# Highlight Agent Flow Architecture

## Overview
When a user highlights text in the document reader, a floating toolbar appears with actions. Each action routes to a specific agent that processes the highlighted content.

## Highlight Capture

### Frontend
1. User selects text in `DocumentReader` component
2. `useHighlight` hook captures:
   - `selected_text`: The highlighted string
   - `section_id`: UUID of the containing section
   - `document_id`: UUID of the document
   - `page_number`: Page where highlight occurred
   - `position_json`: Bounding box / DOM range
3. `HighlightToolbar` appears near selection with actions:
   - 🔍 Semantic Search
   - 🔤 Keyword Search
   - 🌐 Research on Web
   - 📝 Summarize
   - 📐 Explain Formula
   - ❓ Ask Agent

### Backend
On action click, frontend POSTs to `/api/v1/agents/{action}`

## Agent Types

### 1. Semantic Search
- Uses pgvector cosine similarity
- Embedding of `selected_text` compared to all DocumentSection embeddings
- Returns top-k sections from the same or other documents
- LLM rank: Low (simple vector search)

### 2. Keyword Search
- Uses PostgreSQL `tsvector` full-text search
- Matches `selected_text` against `content_original` and `content_translated`
- Supports Vietnamese text search
- Returns ranked sections
- LLM rank: Low (no LLM needed)

### 3. Research Agent
- Trigger: "Research on Web"
- LLM rank: High
- Flow:
  1. LLM generates search queries from `selected_text`
  2. Crawl4AI searches web with queries
  3. Extract content from top-N results
  4. LLM synthesizes answer with citations
  5. Store result in Highlight
- Output: Synthesized answer + source URLs

### 4. Summarize Agent
- Trigger: "Summarize"
- LLM rank: Medium
- Flow:
  1. Fetch surrounding context (current + adjacent sections)
  2. Send to LLM with instruction:
     "Summarize the following text. Preserve all formulas as-is. Explain each formula's meaning separately."
  3. Store result
- Output: Summary + formula explanations

### 5. Formula Agent
- Trigger: "Explain Formula" (auto-detected if selection contains math)
- LLM rank: High
- Flow:
  1. Extract LaTeX from section metadata
  2. If no LaTeX, run pix2tex on selection screenshot
  3. Send LaTeX + context to LLM:
     "Explain this formula: {latex}. Define each variable and explain the operation."
  4. Store result
- Output: Variable definitions + conceptual explanation

### 6. Ask Agent
- Trigger: "Ask Agent" (custom question)
- LLM rank: Medium
- Flow:
  1. User provides custom question
  2. Fetch document context (current section + summary)
  3. Send to LLM with question
  4. Store result
- Output: Direct answer based on document context

## Result Display
- `AgentResultPanel` opens as right-side drawer
- Tabs: Result | Sources | Related Sections
- Results stored in Highlight record for history
- User can re-run or modify query

## Data Model
```
Highlight:
  id: UUID
  document_id: UUID
  section_id: UUID
  selected_text: string
  position_json: JSON
  action_type: enum [semantic_search, keyword_search, research, summarize, formula, ask]
  agent_results_json: JSON {result, sources, related_sections}
  created_at: datetime
```
