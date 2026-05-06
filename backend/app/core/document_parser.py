import io
import os
import re
import uuid
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document as DocxDocument
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from PIL import Image
import numpy as np

from app.core.ocr_engine import ocr_image
from app.core.storage import get_storage_path

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Heading detection regex (for subsection detection within TOC sections)
# ---------------------------------------------------------------------------
HEADING_RE = re.compile(
    r'^\s*(?:'
    r'(?P<md>#{1,6})\s+(?P<md_title>.+)|'
    r'(?P<num>(?P<num_prefix>\d+(?:\.\d+)*|[A-Z](?:\.\d+)+))\s+(?P<num_title>[A-Z][^\s].*)|'
    r'(?P<named>(?i:Chapter|Chương|Appendix|Phụ\s+lục|Part|Section)\s+[A-Z\dIVX]+)[\.:\s]+(?P<named_title>.+)|'
    r'(?P<roman>(?P<roman_prefix>I{1,3}|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV))[.\s]+(?P<roman_title>[A-Z].+)'
    r')\s*$',
    re.MULTILINE
)

# Preamble / non-content TOC entries to filter out
_PREAMBLE_RE = re.compile(
    r'^(Table\s+of\s+)?Contents$|'
    r'^List\s+of\s+(Figures|Tables|Abbreviations|Symbols|Equations)$|'
    r'^(Preface|Foreword|Acknowledgments?|Acknowledgements?|Dedication|Copyright|About\s+the\s+Author|Index|Cover|Title\s+Page)$',
    re.IGNORECASE
)


def parse_document(file_path: str, file_type: str) -> Tuple[List[Dict[str, Any]], Optional[List[Dict[str, Any]]], Dict[str, Any]]:
    """Parse a document into ordered sections, optional TOC, and extracted images.
    
    Returns: (sections_list, toc_entries_or_None, images_dict)
    """
    if file_type.lower() == "pdf":
        return parse_pdf(file_path)
    elif file_type.lower() in ["docx", "doc"]:
        sections = parse_docx(file_path)
        return sections, None, {}
    elif file_type.lower() in ["txt", "md"]:
        sections = parse_text(file_path)
        return sections, None, {}
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


# ---------------------------------------------------------------------------
# PDF parsing — marker-pdf with GPU (primary), PyMuPDF fallback
# ---------------------------------------------------------------------------

# Cache marker-pdf model dict globally to avoid reloading on every parse
_marker_model_dict: Optional[Dict[str, Any]] = None


def _get_marker_models() -> Dict[str, Any]:
    """Lazy-load and cache marker-pdf models (uses GPU if available)."""
    global _marker_model_dict
    if _marker_model_dict is None:
        from marker.models import create_model_dict
        _marker_model_dict = create_model_dict()
        logger.info("marker-pdf models loaded (GPU: %s)", 
                    _marker_model_dict.get("device", "cpu"))
    return _marker_model_dict


def parse_pdf(file_path: str) -> Tuple[List[Dict[str, Any]], Optional[List[Dict[str, Any]]], Dict[str, Any]]:
    """Extract sections from PDF using marker-pdf HTML renderer with GPU.
    
    Falls back to PyMuPDF TOC-driven extraction if marker-pdf fails.
    
    Returns: (sections, toc_entries, images_dict)
    """
    import traceback
    try:
        sections, toc_entries, images = _parse_with_marker(file_path)
        if sections:
            logger.info("marker-pdf parsed %d sections from %s", len(sections), file_path)
            return sections, toc_entries, images
    except Exception as exc:
        logger.error("marker-pdf failed for %s: %s", file_path, exc)
        logger.error("marker-pdf traceback:\n%s", traceback.format_exc())
    
    logger.warning("Falling back to PyMuPDF for %s", file_path)
    sections, toc_entries = _parse_with_pymupdf(file_path)
    return sections, toc_entries, {}


def _parse_with_marker(file_path: str) -> Tuple[List[Dict[str, Any]], Optional[List[Dict[str, Any]]], Dict[str, Any]]:
    """Parse PDF with marker-pdf Markdown renderer and split into sections.
    
    Uses Markdown renderer for fast processing. Keeps HTML <sup>/<sub> tags
    in output — frontend renders them via rehype-raw.
    """
    from marker.converters.pdf import PdfConverter
    
    logger.info("_parse_with_marker starting for %s", file_path)
    
    model_dict = _get_marker_models()
    logger.info("marker-pdf models loaded")
    
    converter = PdfConverter(
        artifact_dict=model_dict,
        renderer="marker.renderers.markdown.MarkdownRenderer",
        config={"disable_ocr": True, "pdftext_workers": 1},
    )
    logger.info("PdfConverter created, calling converter...")
    
    md_output = converter(file_path)
    logger.info("converter returned, markdown length=%s", len(md_output.markdown) if md_output.markdown else 0)
    
    md_text = md_output.markdown
    metadata = md_output.metadata or {}
    
    if not md_text or not md_text.strip():
        logger.warning("marker-pdf returned empty markdown")
        return [], None, {}
    
    # Build TOC entries from marker-pdf metadata
    toc_entries = _build_toc_from_metadata(metadata)
    logger.info("TOC entries: %s", len(toc_entries) if toc_entries else 0)
    
    # Split markdown by headings
    sections = _split_marker_markdown(md_text, toc_entries)
    logger.info("Split into %s sections", len(sections))
    
    return sections, toc_entries, {}


def _build_toc_from_metadata(metadata: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """Build TOC entries from marker-pdf metadata."""
    toc_raw = metadata.get("table_of_contents", [])
    if not toc_raw:
        return None
    
    toc_entries: List[Dict[str, Any]] = []
    for item in toc_raw:
        title = item.get("title", "")
        if not title:
            continue
        level = item.get("heading_level")
        if level is None:
            # Infer level from heading prefix or default to 1
            level = _infer_heading_level(title)
        toc_entries.append({
            "title": title,
            "level": level,
            "page": item.get("page_id"),
        })
    
    return toc_entries if toc_entries else None


def _infer_heading_level(title: str) -> int:
    """Infer heading level from title prefix patterns."""
    stripped = title.strip()
    if re.match(r'^\d+\.\d+\.\d+', stripped):
        return 3
    if re.match(r'^\d+\.\d+', stripped):
        return 2
    if re.match(r'^[A-Z]\.\d+', stripped):
        return 2
    if re.match(r'^Appendix', stripped, re.IGNORECASE):
        return 1
    return 1


def _split_marker_markdown(md_text: str, toc_entries: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Split marker-pdf Markdown output into sections based on ATX headings.
    
    Only splits on level 1 and 2 headings (Chapters and main sections).
    Deeper headings (###+) are kept as content within their parent section.
    Preserves HTML <sup>/<sub> tags for frontend rendering via rehype-raw.
    """
    # Step 1: Clean raw markdown before splitting
    md_text = _clean_marker_content(md_text)
    lines = md_text.splitlines()
    
    # Step 2: Find heading positions — ONLY level 1 and 2
    heading_pattern = re.compile(r'^(#{1,2})\s+(.+)$')
    heading_positions: List[Tuple[int, int, str]] = []  # (line_idx, level, title)
    
    for i, line in enumerate(lines):
        m = heading_pattern.match(line)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            heading_positions.append((i, level, title))
    
    if not heading_positions:
        # No headings — return entire text as one section
        return [{
            "section_order": 1,
            "page_number": None,
            "section_type": "text",
            "content_original": md_text.strip(),
            "latex": None,
            "metadata_json": {"source": "marker-pdf", "heading_level": 0},
        }]
    
    sections: List[Dict[str, Any]] = []
    
    for idx, (pos, level, title) in enumerate(heading_positions):
        start = pos
        end = heading_positions[idx + 1][0] if idx + 1 < len(heading_positions) else len(lines)
        
        section_lines = lines[start:end]
        content = "\n".join(section_lines).strip()
        
        if not content:
            continue
        
        # Skip TOC sections
        if _is_marker_toc_section(title, content):
            continue
        
        sections.append({
            "section_order": idx + 1,
            "page_number": None,
            "section_type": "heading",
            "content_original": content,
            "latex": None,
            "metadata_json": {
                "heading_level": level,
                "heading_title": title,
                "source": "marker-pdf",
            },
        })
    
    # Re-number sections sequentially
    for i, sec in enumerate(sections, start=1):
        sec["section_order"] = i
    
    return sections


# ---------------------------------------------------------------------------
# marker-pdf post-processing cleanup
# ---------------------------------------------------------------------------

def _clean_marker_content(text: str) -> str:
    """Clean marker-pdf Markdown output: tables, pipe artifacts.
    
    NOTE: We intentionally KEEP HTML <sup> and <sub> tags.
    The frontend uses rehype-raw to render them properly.
    """
    lines = text.splitlines()
    cleaned: List[str] = []
    in_table = False
    table_buffer: List[str] = []
    
    for line in lines:
        stripped = line.strip()
        
        # Detect table start/end
        is_table_row = stripped.startswith('|') and stripped.endswith('|')
        is_table_sep = re.match(r'^\|[\s\-:|]+\|$', stripped)
        
        if is_table_row or is_table_sep:
            in_table = True
            table_buffer.append(line)
            continue
        
        if in_table:
            # Flush table buffer only if it's a REAL table
            cleaned.extend(_clean_table_buffer(table_buffer))
            table_buffer = []
            in_table = False
        
        # Skip lines that are just pipes (broken table artifacts)
        if re.match(r'^(\|\s*)+$', stripped):
            continue
        
        # Skip lines that are just dashes with pipes (broken separators)
        if re.match(r'^(\|[\s\-]+)+\|$', stripped):
            continue
        
        # Clean inline pipe artifacts in non-table text
        # (e.g. "signals... | with an RF antenna. | | |")
        if '|' in line and not is_table_row:
            line = _clean_inline_pipes(line)
        
        cleaned.append(line)
    
    # Flush remaining table buffer
    if table_buffer:
        cleaned.extend(_clean_table_buffer(table_buffer))
    
    text = "\n".join(cleaned)
    
    # Step 2: Clean up excessive blank lines
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    
    # Step 3: Fix marker-pdf artifact: backslash before closing $$
    text = re.sub(r'\\\$\$', '$$', text)
    
    # Step 4: Normalize orphaned lettered list items
    # marker-pdf sometimes drops the bullet from sub-list items like (a), (b), (c)
    text = re.sub(r'^(\s*)\(([a-e])\)\s+', r'\1- (\2) ', text, flags=re.MULTILINE)
    
    # Step 5: Convert Greek gamma + spacing macron to LaTeX inline math
    # marker-pdf outputs γ¯ (U+03B3 + U+00AF) instead of \bar{\gamma}
    text = text.replace('\u03b3\u00af', r'\(\bar{\gamma}\)')
    
    # Step 6: Remove null bytes
    text = text.replace('\x00', '')
    
    return text


def _clean_table_buffer(buffer: List[str]) -> List[str]:
    """Clean a Markdown table buffer and return readable text.
    
    Only treats buffer as a real table if it has a separator row
    (e.g. |---|---|) which is required for valid Markdown tables.
    Otherwise returns the lines as normal text with pipes cleaned.
    """
    if not buffer:
        return []
    
    # Check if this is a TOC table (lots of page numbers and short entries)
    is_toc_table = False
    toc_markers = 0
    for line in buffer:
        stripped = line.strip()
        if re.search(r'(?:\d+\s*\|\s*){2,}', stripped):
            toc_markers += 1
        if re.search(r'\|\s*\d{1,4}\s*\|$', stripped):
            toc_markers += 1
    if toc_markers >= 3:
        is_toc_table = True
    
    if is_toc_table:
        return []  # Drop TOC tables entirely
    
    # Check for separator row — REQUIRED for a real markdown table
    has_separator = any(
        re.match(r'^\|[\s\-:|]+\|$', line.strip())
        for line in buffer
    )
    
    if not has_separator:
        # Not a real table — just clean inline pipes and return as text
        result: List[str] = []
        for line in buffer:
            cleaned = _clean_inline_pipes(line)
            if cleaned.strip():
                result.append(cleaned)
        return result
    
    # For regular tables, convert to readable text
    result: List[str] = []
    for line in buffer:
        stripped = line.strip()
        # Skip separator lines
        if re.match(r'^\|[\s\-:|]+\|$', stripped):
            continue
        # Extract cell contents
        cells = [c.strip() for c in stripped.strip('|').split('|')]
        # Filter empty cells and join with commas
        cells = [c for c in cells if c]
        if cells:
            result.append(', '.join(cells))
    
    if result:
        return ['[Table]'] + result + ['[/Table]']
    return []


def _clean_inline_pipes(line: str) -> str:
    """Clean pipe artifacts in non-table text lines."""
    # Pattern: trailing pipes after sentence (e.g. "...antenna. | | |")
    # Keep the sentence, remove trailing pipes
    line = re.sub(r'\s+\|\s*\|\s*\|\s*$', '', line)
    line = re.sub(r'\s+\|\s*\|\s*$', '', line)
    line = re.sub(r'\s+\|\s*$', '', line)
    
    # Pattern: pipes used as separators in the middle of text
    # e.g. "word1 | word2 | word3" — if it's not a proper table, replace with commas
    if line.count('|') >= 2 and not line.strip().startswith('|'):
        # Check if this looks like a table row (balanced pipes, multiple columns)
        parts = line.split('|')
        if len(parts) >= 3 and all(len(p.strip()) < 50 for p in parts[1:-1]):
            # Likely a table row embedded in text — convert to comma list
            inner = [p.strip() for p in parts[1:-1] if p.strip()]
            if inner:
                line = parts[0] + ' (' + ', '.join(inner) + ') ' + parts[-1]
    
    return line


def _is_marker_toc_section(title: str, content: str) -> bool:
    """Detect if a section is the Table of Contents from marker-pdf output."""
    title_stripped = title.strip().lower()
    
    # Title-based detection
    if title_stripped in ('contents', 'table of contents', 'mục lục', '目录', '目次'):
        return True
    
    # Content-based detection: TOC sections have lots of pipe characters and page numbers
    lines = content.splitlines()
    pipe_lines = 0
    page_num_lines = 0
    for line in lines:
        stripped = line.strip()
        if '|' in stripped:
            pipe_lines += 1
        if re.search(r'\|\s*\d{1,4}\s*\|?$', stripped):
            page_num_lines += 1
    
    # If >50% of lines have pipes and there are page numbers, it's a TOC
    if len(lines) > 3 and pipe_lines > len(lines) * 0.3 and page_num_lines >= 3:
        return True
    
    return False


def _parse_with_pymupdf(file_path: str) -> Tuple[List[Dict[str, Any]], Optional[List[Dict[str, Any]]]]:
    """Fallback PyMuPDF TOC-driven extraction."""
    doc = fitz.open(file_path)
    pages_text: List[str] = []
    for page in doc:
        text = page.get_text()
        if text.strip():
            pages_text.append(text)
    doc.close()
    
    if not pages_text:
        sections = _ocr_pdf_pages(file_path)
        return sections, None
    
    toc_entries, first_body_page_idx = _extract_toc_from_pages(pages_text)
    body_pages = pages_text[first_body_page_idx:]
    body_text = "\n\n".join(body_pages)
    body_text = _clean_extracted_text(body_text)
    body_text = _join_broken_lines(body_text)
    
    if not toc_entries:
        sections = _split_markdown_by_headings(body_text, source="pymupdf")
        return sections, None
    
    sections = _split_by_toc_entries(body_text, toc_entries)
    sections = _detect_subsections(sections)
    
    return sections, toc_entries


def _extract_toc_from_pages(pages_text: List[str]) -> Tuple[List[Dict[str, Any]], int]:
    """Scan first pages for TOC and extract entries, handling multi-line entries.
    
    PDF extractors like PyMuPDF often split a single TOC entry across multiple lines:
      "1.1"
      "History of Wireless Communications . . . . . . . . . . . . . . . . ."
      "1"
    This function merges such fragments before parsing.
    
    Returns: (toc_entries, first_body_page_index)
    """
    toc_entries: List[Dict[str, Any]] = []
    first_body_page = 0
    
    for page_idx, page_text in enumerate(pages_text[:10]):  # Check first 10 pages
        lines = page_text.splitlines()
        if not lines:
            continue
        
        # Check if this page starts with "Contents" or "Table of Contents"
        first_non_empty = ""
        for line in lines:
            stripped = line.strip()
            if stripped:
                first_non_empty = stripped
                break
        
        is_toc_page = _is_toc_heading(first_non_empty)
        
        # Also check if page has many TOC lines
        if not is_toc_page:
            toc_line_count = sum(1 for line in lines if _is_toc_line(line.strip()))
            if toc_line_count >= 5:
                is_toc_page = True
        
        if is_toc_page:
            # Collect all non-empty, non-heading lines from this TOC page
            raw_lines = [
                line.strip()
                for line in lines
                if line.strip() and not _is_toc_heading(line.strip())
            ]
            
            # Merge multi-line entries before parsing
            merged_entries = _merge_toc_lines(raw_lines)
            
            for merged in merged_entries:
                entry = _parse_toc_entry(merged)
                if entry:
                    toc_entries.append(entry)
            
            first_body_page = page_idx + 1
        elif toc_entries and not is_toc_page:
            # We had TOC pages but this one doesn't look like TOC — TOC section ended
            break
    
    # Filter preamble entries
    toc_entries = _filter_toc_entries(toc_entries)
    
    return toc_entries, first_body_page


def _merge_toc_lines(lines: List[str]) -> List[str]:
    """Merge lines that form a single logical TOC entry.
    
    A TOC entry may be split across lines:
      Chapter:   "1"  "Overview of Wireless Communications"  "1"
      Section:   "1.1"  "History of Wireless..."  "1"
      Appendix:  "A"  "Representation of..."  "576"
    
    Some entries may also be on a single line:
      "1.1 History of Wireless Communications . . . . . . . . . . . . . . . . . 1"
    """
    if not lines:
        return []
    
    # Section number: "1", "1.1", "1.1.3", "A", "B.1" (but not large page numbers like "293")
    _SECTION_NUM_RE = re.compile(r'^(\d{1,2}(?:\.\d+)*|[A-Z](?:\.\d+)*)$')
    # Standalone page number: 1-4 digits, non-zero (typically follows a title)
    _PAGE_NUM_RE = re.compile(r'^[1-9]\d{0,3}$')
    # Pure dots/spaces — filler lines to skip
    _DOTS_ONLY_RE = re.compile(r'^[\s\.]+$')
    # A new entry that has its number and title on the same line (e.g. "C Matrix Definitions...")
    _NEW_ENTRY_RE = re.compile(r'^(\d{1,2}(?:\.\d+)*|[A-Z](?:\.\d+)*)\s+\S')
    
    merged: List[str] = []
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # Skip pure dot/spacer lines
        if _DOTS_ONLY_RE.match(line):
            i += 1
            continue
        
        # Case 1: Line is a section number (e.g., "1", "1.1", "A", "B.1")
        m = _SECTION_NUM_RE.match(line)
        if m:
            number = m.group(1)
            parts: List[str] = [number]
            i += 1
            
            # Absorb subsequent title line(s) until we hit a page number or new section
            while i < len(lines):
                next_line = lines[i]
                
                # If we already have a title, a small number is almost certainly a page
                # number (check this BEFORE section-number to avoid "1" being treated
                # as a new chapter when it is actually the page for the current entry).
                if len(parts) > 1 and _PAGE_NUM_RE.match(next_line):
                    parts.append(next_line)
                    i += 1
                    break
                
                # Stop at another section number
                if _SECTION_NUM_RE.match(next_line):
                    break
                
                # Stop at a new entry that has its number and title on the same line
                # (e.g. "C Matrix Definitions..." starts a new chapter entry)
                if _NEW_ENTRY_RE.match(next_line):
                    break
                
                # Absorb standalone page number and finish this entry
                if _PAGE_NUM_RE.match(next_line):
                    parts.append(next_line)
                    i += 1
                    break
                
                # Skip pure dot lines
                if _DOTS_ONLY_RE.match(next_line):
                    i += 1
                    continue
                
                # Absorb as title text
                parts.append(next_line)
                i += 1
            
            merged.append(" ".join(parts))
            continue
        
        # Case 2: Orphaned standalone page number — attach to previous entry
        if _PAGE_NUM_RE.match(line) and merged:
            merged[-1] = f"{merged[-1]} {line}"
            i += 1
            continue
        
        # Case 3: Single-line complete entry or standalone title
        merged.append(line)
        i += 1
    
    return merged


def _parse_toc_entry(line: str) -> Optional[Dict[str, Any]]:
    """Parse a single TOC line into {title, level, page}.
    
    Handles formats like:
      "1 Overview of Wireless Communications"
      "1.1 History of Wireless Communications . . . . . . . . . . . . . . . . . 1"
      "A.1 Probability Theory . . . . . . . . . . . . . . . . . . . . . . . . 580"
    """
    stripped = line.strip()
    if not stripped:
        return None
    
    # Remove dot leaders and any trailing page numbers after them
    cleaned = re.sub(r'(?:\.\s*){2,}(?:\s+\d+)*\s*$', '', stripped).strip()
    cleaned = re.sub(r'(?:\.\s*){2,}\s*$', '', cleaned).strip()  # trailing dot leaders without page
    # Remove trailing standalone page numbers (may be more than one)
    while re.search(r'\s+\d+\s*$', cleaned):
        cleaned = re.sub(r'\s+\d+\s*$', '', cleaned).strip()
    
    if not cleaned:
        return None
    
    # Skip preamble entries
    if _PREAMBLE_RE.match(cleaned):
        return None
    
    # Skip orphaned page numbers or other non-content entries
    if re.match(r'^\d+$', cleaned):
        return None
    
    # Determine level from prefix
    level = 1
    if re.match(r'^\d+\.\d+\.\d+', cleaned):
        level = 3
    elif re.match(r'^\d+\.\d+', cleaned):
        level = 2
    elif re.match(r'^[A-Z]\.\d+', cleaned):
        level = 2
    elif re.match(r'^Appendix', cleaned, re.IGNORECASE):
        level = 1
    
    return {"title": cleaned, "level": level, "page": None}


def _filter_toc_entries(toc_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove preamble and non-content entries from TOC."""
    if not toc_entries:
        return []
    
    # Find the first "real" chapter entry
    first_chapter_idx = -1
    for i, entry in enumerate(toc_entries):
        title = entry.get("title", "")
        if re.match(r'^(Chapter|Chương|Phần|Part)\s+\d+', title, re.IGNORECASE):
            first_chapter_idx = i
            break
        if re.match(r'^\d+(\.\d+)*\s+\w', title):
            first_chapter_idx = i
            break
        if re.match(r'^Appendix\s+[A-Z]', title, re.IGNORECASE):
            first_chapter_idx = i
            break
    
    if first_chapter_idx >= 0:
        filtered = toc_entries[first_chapter_idx:]
    else:
        filtered = list(toc_entries)
    
    # Skip preamble and pure roman numeral entries
    _ROMAN_NUMERAL_RE = re.compile(r'^[IVXLCDM]+$', re.IGNORECASE)
    filtered = [
        e for e in filtered
        if not _PREAMBLE_RE.match(e.get("title", ""))
        and not _ROMAN_NUMERAL_RE.match(e.get("title", ""))
    ]
    return filtered


def _split_by_toc_entries(body_text: str, toc_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Split body text into sections using TOC entries as delimiters.
    
    For each TOC entry, find its heading in the body and collect all text
    until the next TOC heading.
    """
    sections: List[Dict[str, Any]] = []
    lines = body_text.splitlines()
    
    # Build a mapping of line index -> TOC entry for exact heading matches
    toc_positions: List[Tuple[int, Dict[str, Any]]] = []
    
    for entry in toc_entries:
        title = entry["title"]
        # Try to find exact match in body lines
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Exact match
            if stripped == title:
                toc_positions.append((i, entry))
                break
            # Match without trailing dots/spaces
            cleaned = re.sub(r'(?:\.\s*){2,}\s*$', '', stripped).strip()
            if cleaned == title:
                toc_positions.append((i, entry))
                break
            # Substring match: TOC title is contained in line
            if title in stripped and len(stripped) < len(title) + 20:
                toc_positions.append((i, entry))
                break
            # Try joining with next line (headings may be split across lines)
            # Only accept if the joined text is CLOSE to the title length
            # to avoid matching titles embedded inside body paragraphs
            if i + 1 < len(lines):
                joined = stripped + " " + lines[i + 1].strip()
                if joined == title:
                    toc_positions.append((i, entry))
                    break
                # Fuzzy: title must start at beginning of joined text
                if joined.startswith(title) and len(joined) < len(title) + 10:
                    toc_positions.append((i, entry))
                    break
            # Try joining with previous line
            if i > 0:
                joined = lines[i - 1].strip() + " " + stripped
                if joined == title:
                    toc_positions.append((i - 1, entry))
                    break
                if joined.startswith(title) and len(joined) < len(title) + 10:
                    toc_positions.append((i - 1, entry))
                    break
    
    if not toc_positions:
        # No TOC headings found in body — fall back to heading detection
        return _split_markdown_by_headings(body_text, source="pymupdf")
    
    # Build sections from TOC positions
    for idx, (pos, entry) in enumerate(toc_positions):
        start = pos
        end = toc_positions[idx + 1][0] if idx + 1 < len(toc_positions) else len(lines)
        
        section_lines = lines[start:end]
        content = "\n".join(section_lines).strip()
        
        if not content:
            continue
        
        sections.append({
            "section_order": idx + 1,
            "page_number": None,
            "section_type": "heading" if entry["level"] <= 2 else "text",
            "content_original": content,
            "latex": None,
            "metadata_json": {
                "heading_level": entry["level"],
                "heading_title": entry["title"],
                "source": "toc",
            },
        })
    
    return sections


def _detect_subsections(sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Detect deeper numbered subsections (e.g. 1.1.1, 2.3.4) within each TOC section.
    
    Splits a TOC section into multiple sections when numbered sub-headings are found.
    Does NOT split unnumbered italic subheadings (e.g. "Wi-Fi Systems") — those
    remain as part of the parent section content.
    """
    result: List[Dict[str, Any]] = []
    
    for parent in sections:
        content = parent.get("content_original", "")
        lines = content.splitlines()
        
        # Find numbered subsection headings within this section
        sub_positions: List[Tuple[int, int, str]] = []  # (line_idx, level, title)
        
        for i, line in enumerate(lines):
            level, title = _detect_subsection_heading(line)
            if level > parent["metadata_json"]["heading_level"]:
                sub_positions.append((i, level, title))
        
        if not sub_positions:
            # No subsections — keep parent as-is
            result.append(parent)
            continue
        
        # Split parent content by subsection positions
        first_sub_idx = sub_positions[0][0]
        parent_content = "\n".join(lines[:first_sub_idx]).strip()
        
        if parent_content:
            result.append({
                "section_order": parent["section_order"],
                "page_number": parent.get("page_number"),
                "section_type": "heading",
                "content_original": parent_content,
                "latex": None,
                "metadata_json": dict(parent["metadata_json"]),
            })
        
        # Each subsection becomes its own section
        for idx, (pos, level, title) in enumerate(sub_positions):
            start = pos
            end = sub_positions[idx + 1][0] if idx + 1 < len(sub_positions) else len(lines)
            
            section_lines = lines[start:end]
            sub_content = "\n".join(section_lines).strip()
            
            if not sub_content:
                continue
            
            result.append({
                "section_order": parent["section_order"] + idx + 1,
                "page_number": None,
                "section_type": "text",
                "content_original": sub_content,
                "latex": None,
                "metadata_json": {
                    "heading_level": level,
                    "heading_title": title,
                    "source": "subsection",
                    "parent_title": parent["metadata_json"].get("heading_title", ""),
                },
            })
    
    # Re-number all sections sequentially
    for i, sec in enumerate(result, start=1):
        sec["section_order"] = i
    
    return result


def _detect_subsection_heading(line: str) -> Tuple[int, str]:
    """Detect numbered subsection headings (1.1.1, 2.3.4, etc.).
    
    Only detects headings with a numeric prefix like "1.1.1 Title".
    Does NOT detect unnumbered italic subheadings — those remain as
    part of the parent section content.
    """
    stripped = line.strip()
    if not stripped:
        return 0, ""
    
    # Pattern: number prefix + title (1.1.1, 2.3.4, etc.)
    m = re.match(r'^(\d+(?:\.\d+)*)\s+([A-Z][^\n]{2,})$', stripped)
    if m:
        prefix = m.group(1)
        title = m.group(2).strip()
        # Reject if it looks like a TOC line
        if _is_toc_line(stripped):
            return 0, ""
        # Reject if title ends with period (sentence, not heading)
        if title.endswith("."):
            return 0, ""
        dots = prefix.count(".")
        return dots + 1, stripped
    
    return 0, ""
    
    # Pattern 1: number prefix + title (1.1.1, 2.3.4, etc.)
    m = re.match(r'^(\d+(?:\.\d+)*)\s+([A-Z][^\n]{2,})$', stripped)
    if m:
        prefix = m.group(1)
        title = m.group(2).strip()
        # Reject if it looks like a TOC line
        if _is_toc_line(stripped):
            return 0, ""
        # Reject if title ends with period (sentence, not heading)
        if title.endswith("."):
            return 0, ""
        dots = prefix.count(".")
        return dots + 1, stripped
    
    # Pattern 2: deep subheading without number — short title-case line
    # e.g. "Wi-Fi Systems", "Cellular Systems", "Channel Model"
    # Requirements:
    #   - 3-40 chars
    #   - 2-5 words
    #   - Title case (each major word starts with uppercase)
    #   - No period at end
    #   - Not a TOC line
    #   - Not a sentence fragment (no common verbs)
    if 3 < len(stripped) <= 40:
        words = stripped.split()
        if 2 <= len(words) <= 5:
            # Check title case (allow common lowercase words)
            lower_words = {"of", "the", "and", "in", "for", "to", "with", "a", "an", "on", "at", "by"}
            is_title_case = all(
                w[0].isupper() or w.lower() in lower_words
                for w in words if w
            )
            if is_title_case and not stripped.endswith("."):
                if not _is_toc_line(stripped):
                    # Extra guard: reject if it looks like a sentence start
                    # (contains common sentence words like "The", "This", "These")
                    sentence_starts = {"the", "this", "these", "those", "there", "they", "it", "he", "she", "we", "i"}
                    if words[0].lower() not in sentence_starts:
                        return 4, stripped  # level 4 = deep sub-subsection
    
    return 0, ""


def _detect_heading(line: str, allow_md: bool = True) -> Tuple[int, str]:
    """Return (level, title) for a line. level=0 means not a heading."""
    if _is_toc_line(line):
        return 0, ""
    stripped = line.strip()
    m = HEADING_RE.match(stripped)
    if not m:
        return 0, ""
    if m.group("md"):
        if not allow_md:
            return 0, ""
        return len(m.group("md")), m.group("md_title").strip()
    if m.group("num"):
        num_prefix = m.group("num_prefix")
        num_title = m.group("num_title") or ""
        if num_title and not num_title[0].isupper():
            return 0, ""
        if len(stripped) > 120 or stripped.endswith("."):
            return 0, ""
        dots = num_prefix.count(".")
        return dots + 1, stripped
    if m.group("named"):
        named_title = m.group("named_title") or ""
        if not named_title or not named_title[0].isupper():
            return 0, ""
        if len(stripped) > 120 or stripped.endswith("."):
            return 0, ""
        return 1, stripped
    if m.group("roman"):
        roman_title = m.group("roman_title") or ""
        if not roman_title or not roman_title[0].isupper():
            return 0, ""
        if len(stripped) > 120 or stripped.endswith("."):
            return 0, ""
        return 1, stripped
    return 0, ""


def _is_toc_line(line: str) -> bool:
    """Check if a single line looks like a Table of Contents entry."""
    stripped = line.strip()
    if not stripped:
        return False
    
    # Line is mostly dots/spaces
    if re.match(r'^[\s\.]+$', stripped):
        return True
    
    # Any dot-page leader pattern anywhere in the line
    if re.search(r'(?:\.\s*){2,}\s*\d{1,4}', stripped):
        return True
    
    # Starts with section number, has title, ends with page number
    m = re.match(
        r'^(?:\d+(?:\.\d+)*|[A-Z]\.\d+(?:\.\d+)*|Chapter|Chương|Appendix|Phụ\s+lục|Part|Section|Figure|Table|Bảng|Hình)\s+(.+?)\s+(\d{1,4})\s*$',
        stripped,
        re.IGNORECASE,
    )
    if m and re.search(r'[A-Za-z]{3,}', m.group(1)):
        return True
    return False


def _is_toc_heading(text: str) -> bool:
    """Check if text is a Table of Contents heading."""
    stripped = text.strip()
    return bool(re.match(
        r'^(Table of\s+)?Contents|Mục\s+lục|目录|目次|Inhaltsverzeichnis|Sommaire|Índice|Table des matières$',
        stripped,
        re.IGNORECASE,
    ))


def _is_toc(text: str) -> bool:
    """Heuristic to detect Table of Contents blocks."""
    lines = text.strip().splitlines()
    if len(lines) < 2:
        return False
    toc_lines = 0
    for line in lines:
        if _is_toc_line(line):
            toc_lines += 1
    return toc_lines >= 3


def _find_toc_regions(is_toc: List[bool], max_gap: int = 3, min_entries: int = 3) -> List[Tuple[int, int]]:
    """Find contiguous regions of TOC lines, allowing small gaps."""
    regions: List[Tuple[int, int]] = []
    in_region = False
    start = 0
    toc_count = 0
    gap_count = 0
    
    for i, toc in enumerate(is_toc):
        if toc:
            if not in_region:
                in_region = True
                start = i
                toc_count = 0
                gap_count = 0
            toc_count += 1
        else:
            if in_region:
                gap_count += 1
                if gap_count > max_gap:
                    if toc_count >= min_entries:
                        regions.append((start, i - gap_count))
                    in_region = False
    
    if in_region and toc_count >= min_entries:
        regions.append((start, len(is_toc)))
    
    return regions


def _clean_extracted_text(text: str) -> str:
    """Remove page-number artifacts, null bytes, and TOC dot leaders."""
    text = text.replace('\x00', '')
    lines = text.splitlines()
    cleaned: List[str] = []
    for line in lines:
        stripped = line.strip()
        # Remove standalone page numbers
        if re.match(r'^\d{1,4}\s*$', stripped):
            continue
        # Remove page numbers prefixed to content lines (e.g. "1 waves was...")
        cleaned_line = re.sub(r'^\s*\d{1,4}\s+(?=[a-z])', '', line)
        # Strip trailing TOC dot leaders
        cleaned_line = re.sub(r'(?:\.\s*){2,}\s*$', '', cleaned_line)
        cleaned.append(cleaned_line)
    return '\n'.join(cleaned)


# Lines that end with these are "broken" and should be joined with the next line
_BREAK_BEFORE = re.compile(r'[\(\[\{]$')          # ends with open delimiter
_BREAK_AFTER = re.compile(r'^[\)\]\},;:\.]$')     # next line is just a close delimiter or punctuation
_SENTENCE_END = re.compile(r'[.!?…:;]$')           # line ends a sentence or clause
# word broken with hyphen — check last non-space chars are <letter><hyphen>
_HYPHEN_BREAK = re.compile(r'\S-$')


def _join_broken_lines(text: str) -> str:
    """Join lines that were split across page boundaries."""
    lines = text.splitlines()
    result: List[str] = []
    buffer = ""
    
    _SECTION_NUM_RE = re.compile(
        r'^\s*(?:\d+(?:\.\d+)*|Chapter\s+\d+|Appendix\s+[A-Z]|Part\s+\d+|Section\s+\d+)\s*$',
        re.IGNORECASE,
    )
    _STANDALONE_PAGE_RE = re.compile(r'^\s*\d{1,4}\s*$')
    _ROMAN_PAGE_RE = re.compile(r'^\s*\d{1,4}\s+[ivxlc]+\s*$', re.IGNORECASE)
    
    # Helper: look ahead for next non-empty line
    def _peek_next_non_empty(idx: int) -> Optional[str]:
        for j in range(idx + 1, len(lines)):
            if lines[j].strip():
                return lines[j].strip()
        return None
    
    for i, raw_line in enumerate(lines):
        line = raw_line.rstrip()
        if not line:
            # Empty line — might be a page break. Check if the sentence
            # continues on the next page before flushing.
            if buffer:
                if not _SENTENCE_END.search(buffer):
                    next_line = _peek_next_non_empty(i)
                    if next_line:
                        stripped = next_line.lstrip()
                        first_char = stripped[0] if stripped else ''
                        # Sentence continues if next line starts lowercase
                        is_continuation = (
                            re.match(r'^[a-z\)\]\},;]', next_line) or
                            (first_char.isalpha() and not first_char.isupper())
                        )
                        # But don't cross heading/TOC boundaries
                        if is_continuation and not _detect_heading(next_line)[0] and not _is_toc_line(next_line):
                            continue  # Skip empty line, keep buffer open
                result.append(buffer)
                buffer = ""
            continue
        
        if buffer:
            buf_stripped = buffer.strip()
            
            buf_is_frag = (_SECTION_NUM_RE.match(buf_stripped) or
                           _STANDALONE_PAGE_RE.match(buf_stripped) or
                           _ROMAN_PAGE_RE.match(buf_stripped))
            line_is_frag = (_SECTION_NUM_RE.match(line) or
                            _STANDALONE_PAGE_RE.match(line) or
                            _ROMAN_PAGE_RE.match(line))
            
            if buf_is_frag and line_is_frag:
                result.append(buffer)
                buffer = line
                continue
            
            if line_is_frag:
                result.append(buffer)
                buffer = line
                continue
            
            buf_level, _ = _detect_heading(buffer)
            if buf_level > 0:
                result.append(buffer)
                buffer = line
                continue
            
            if _is_toc_line(line):
                result.append(buffer)
                buffer = line
                continue
            
            next_level, _ = _detect_heading(line)
            if next_level > 0:
                result.append(buffer)
                buffer = line
                continue
            
            should_join = False
            
            if _BREAK_BEFORE.search(buffer):
                should_join = True
            elif _HYPHEN_BREAK.search(buffer):
                should_join = True
            elif _BREAK_AFTER.match(line):
                should_join = True
            elif not _SENTENCE_END.search(buffer):
                stripped_line = line.lstrip()
                first_char = stripped_line[0] if stripped_line else ''
                # Join with lowercase ASCII or punctuation starters
                if re.match(r'^[a-z\)\]\},;]', line):
                    should_join = True
                # Join with any alphabetic starter (handles Unicode ligatures like ﬂ)
                elif first_char.isalpha() and not first_char.isupper() and not buffer.endswith('.'):
                    should_join = True
            
            if should_join:
                if _HYPHEN_BREAK.search(buffer):
                    buffer = buffer[:-1] + line.lstrip()
                else:
                    buffer = buffer + " " + line.lstrip()
                continue
            else:
                result.append(buffer)
                buffer = line
                continue
        
        buffer = line
    
    if buffer:
        result.append(buffer)
    
    return '\n'.join(result)


def _split_markdown_by_headings(md_text: str, source: str = "pymupdf") -> List[Dict[str, Any]]:
    """Split full Markdown text into sections based on heading hierarchy (fallback)."""
    md_text = _clean_extracted_text(md_text)
    lines = md_text.splitlines()
    
    is_toc = [_is_toc_line(line) for line in lines]
    toc_regions = _find_toc_regions(is_toc)
    
    def in_toc_region(idx: int) -> bool:
        for start, end in toc_regions:
            if start <= idx < end:
                return True
        return False
    
    cleaned_lines: List[str] = []
    for i, line in enumerate(lines):
        if in_toc_region(i) or is_toc[i]:
            continue
        cleaned_lines.append(line)
    
    heading_positions: List[Tuple[int, int, str]] = []
    allow_md = source == "text"
    for i, line in enumerate(cleaned_lines):
        level, title = _detect_heading(line, allow_md=allow_md)
        if level > 0:
            heading_positions.append((i, level, title))
    
    sections: List[Dict[str, Any]] = []
    for idx, (pos, level, title) in enumerate(heading_positions):
        start = pos
        end = heading_positions[idx + 1][0] if idx + 1 < len(heading_positions) else len(cleaned_lines)
        
        section_lines = cleaned_lines[start:end]
        content = "\n".join(section_lines).strip()
        
        if not content:
            continue
        
        sections.append({
            "section_order": idx + 1,
            "page_number": None,
            "section_type": "heading" if level <= 2 else "text",
            "content_original": content,
            "latex": None,
            "metadata_json": {
                "heading_level": level,
                "heading_title": title,
                "source": source,
            },
        })
    
    # Clean TOC artifacts
    for sec in sections:
        content = sec.get("content_original") or ""
        content_lines = content.splitlines()
        cleaned_content: List[str] = []
        for line in content_lines:
            stripped = line.strip()
            if _is_toc_line(stripped):
                continue
            cleaned_content.append(line)
        sec["content_original"] = "\n".join(cleaned_content).strip()
    
    # Filter
    filtered: List[Dict[str, Any]] = []
    for sec in sections:
        title = (sec.get("metadata_json") or {}).get("heading_title", "")
        if not title or re.match(r'^\d+(?:\.\d+)*$', title.strip()):
            continue
        if _is_toc_line(title):
            continue
        if re.match(r'^(Figure|Table|Bảng|Hình)\s+\d+', title, re.IGNORECASE):
            continue
        filtered.append(sec)
    
    for i, sec in enumerate(filtered, start=1):
        sec["section_order"] = i
    
    return filtered


def _plain_text_to_markdown(text: str) -> str:
    """Apply lightweight Markdown formatting heuristics to raw plain text."""
    lines = text.splitlines()
    out_lines: List[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            out_lines.append("")
            continue
        if (stripped.isupper() and
            5 <= len(stripped) <= 80 and
            ' ' in stripped and
            not any(c in stripped for c in '.!?;')):
            out_lines.append(f"## {stripped}")
            continue
        out_lines.append(stripped)
    return "\n".join(out_lines)


def _ocr_pdf_pages(file_path: str) -> List[Dict[str, Any]]:
    """OCR all pages and return as text sections."""
    sections: List[Dict[str, Any]] = []
    doc = fitz.open(file_path)
    section_order = 0
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap(dpi=300)
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        text, confidence = ocr_image(img)
        if text and text.strip():
            section_order += 1
            md_text = _plain_text_to_markdown(text).replace('\x00', '')
            sections.append({
                "section_order": section_order,
                "page_number": page_num + 1,
                "section_type": "text",
                "content_original": md_text,
                "latex": None,
                "metadata_json": {"source": "ocr", "confidence": confidence},
            })
    doc.close()
    return sections


# ---------------------------------------------------------------------------
# DOCX parsing
# ---------------------------------------------------------------------------
def parse_docx(file_path: str) -> List[Dict[str, Any]]:
    """Extract Markdown from DOCX preserving styles, tables and formatting."""
    doc = DocxDocument(file_path)
    sections: List[Dict[str, Any]] = []
    section_order = 0
    current_buffer: List[str] = []
    current_type = "text"
    current_level = 0
    current_title = ""
    
    def flush() -> None:
        nonlocal section_order, current_buffer, current_type, current_level, current_title
        if current_buffer:
            section_order += 1
            sections.append({
                "section_order": section_order,
                "page_number": None,
                "section_type": current_type,
                "content_original": "\n\n".join(current_buffer).strip().replace('\x00', ''),
                "latex": None,
                "metadata_json": {
                    "heading_level": current_level,
                    "heading_title": current_title,
                    "source": "python-docx",
                },
            })
            current_buffer = []
            current_type = "text"
            current_level = 0
            current_title = ""
    
    for para in doc.paragraphs:
        md_line, para_type, level, title = _docx_paragraph_to_markdown(para)
        if not md_line:
            continue
        if para_type == "heading":
            flush()
            current_type = "heading"
            current_level = level
            current_title = title
            current_buffer.append(md_line)
            flush()
            continue
        if para_type == "table":
            flush()
            section_order += 1
            sections.append({
                "section_order": section_order,
                "page_number": None,
                "section_type": "table",
                "content_original": md_line.replace('\x00', ''),
                "latex": None,
                "metadata_json": {"source": "python-docx"},
            })
            continue
        current_buffer.append(md_line)
    
    flush()
    
    for table in doc.tables:
        md_table = _docx_table_to_markdown(table)
        if md_table:
            section_order += 1
            sections.append({
                "section_order": section_order,
                "page_number": None,
                "section_type": "table",
                "content_original": md_table.replace('\x00', ''),
                "latex": None,
                "metadata_json": {"source": "python-docx"},
            })
    
    return sections


def _docx_paragraph_to_markdown(para) -> Tuple[str, str, int, str]:
    """Convert a DOCX paragraph to Markdown and detect type."""
    style_name = (para.style.name or "").lower()
    text = para.text.strip()
    if not text:
        return "", "text", 0, ""
    
    if style_name.startswith("heading"):
        level = 1
        m = re.search(r"(\d+)", style_name)
        if m:
            level = int(m.group(1))
        return f"{'#' * level} {text}", "heading", level, text
    
    if para.alignment == WD_PARAGRAPH_ALIGNMENT.CENTER and len(text) < 200:
        return f"<center>\n\n{text}\n\n</center>", "text", 0, ""
    
    parts: List[str] = []
    for run in para.runs:
        run_text = run.text
        if not run_text:
            continue
        if run.bold and run.italic:
            run_text = f"***{run_text}***"
        elif run.bold:
            run_text = f"**{run_text}**"
        elif run.italic:
            run_text = f"*{run_text}*"
        parts.append(run_text)
    
    return "".join(parts), "text", 0, ""


def _docx_table_to_markdown(table) -> str:
    """Convert a DOCX table to Markdown."""
    rows: List[str] = []
    for idx, row in enumerate(table.rows):
        cells = [cell.text.strip().replace("|", "\\|") for cell in row.cells]
        rows.append("| " + " | ".join(cells) + " |")
        if idx == 0 and len(table.rows) > 1:
            rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# TXT / MD parsing
# ---------------------------------------------------------------------------
def parse_text(file_path: str) -> List[Dict[str, Any]]:
    """Parse TXT/MD into sections split by Markdown headings."""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    return _split_markdown_by_headings(content, source="text")
