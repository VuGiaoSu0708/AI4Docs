# AI4Docs - Agent Development Notes

## Architecture Decision Records

### OCR Engine: RapidOCR + EasyOCR
- RapidOCR is lightweight and fast for Vietnamese text
- EasyOCR provides higher accuracy as fallback
- Both use ONNX/PyTorch backends
- Configurable confidence threshold (default 0.7)

### Translation: Section-Ordered vs Line-Parallel
- Chose section-ordered over line-parallel for quality
- Line-parallel is extremely hard for English↔Vietnamese due to sentence length differences
- Section-ordered preserves reading flow and context

### LLM Routing: 3-Tier System
- High: gemma4:31b-cloud (complex reasoning, translation)
- Medium: gemma4:e4b (summarization, synthesis)
- Low: gemma3:4b-cloud (classification, extraction)
- Fallback to .env defaults if DB config missing

### Crawler: Crawl4AI Self-Hosted
- Docker image ~2GB but provides full browser automation
- JS hooks for encrypted content interception
- Screenshot + OCR fallback
- Proxy escalation for anti-bot

### Storage: Local Filesystem
- Simple, fast, no external dependencies
- Docker volume for persistence
- Audit system tracks all files
- Auto-cleanup of temp files

## Known Limitations
1. Semantic search uses keyword fallback until embedding model integrated
2. DOCX export not yet implemented
3. Formula extraction uses placeholder (needs pix2tex model)
4. Title-to-URL search needs search engine API
5. No native PDF viewer (text sections only)

## Future Enhancements
1. Add embedding model (sentence-transformers or OpenAI embeddings)
2. Implement DOCX exporter
3. Add KaTeX/MathJax for formula rendering
4. Native PDF viewer with annotation support
5. Collaborative highlighting
6. Plugin system for custom agents
