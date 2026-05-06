import os
from pathlib import Path
from typing import List, Dict, Any
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


async def export_pdf(sections: List[Dict[str, Any]], output_path: str, mode: str = "bilingual") -> str:
    """Export sections to PDF."""
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=18)

    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
    )

    for section in sections:
        section_type = section.get("section_type", "text")

        if section_type == "heading":
            content = section.get("content_original", "")
            story.append(Paragraph(content, styles["Heading2"]))
        elif section_type == "table":
            content = section.get("content_original", "")
            story.append(Paragraph(content.replace("|", " "), styles["BodyText"]))
        else:
            if mode == "original":
                content = section.get("content_original", "")
                story.append(Paragraph(content, styles["BodyText"]))
            elif mode == "translated":
                content = section.get("content_translated", "") or section.get("content_original", "")
                story.append(Paragraph(content, styles["BodyText"]))
            else:  # bilingual
                orig = section.get("content_original", "")
                trans = section.get("content_translated", "") or "[Not translated]"
                story.append(Paragraph(f"<b>[Original]</b><br/>{orig}", styles["BodyText"]))
                story.append(Spacer(1, 6))
                story.append(Paragraph(f"<b>[Translated]</b><br/>{trans}", styles["BodyText"]))

        story.append(Spacer(1, 12))

    doc.build(story)
    return output_path


async def export_txt(sections: List[Dict[str, Any]], output_path: str, mode: str = "bilingual") -> str:
    """Export sections to TXT."""
    lines = []
    for section in sections:
        section_type = section.get("section_type", "text")
        if section_type == "heading":
            lines.append(f"\n{'=' * 60}")
            lines.append(section.get("content_original", ""))
            lines.append(f"{'=' * 60}\n")
        else:
            if mode == "original":
                lines.append(section.get("content_original", ""))
            elif mode == "translated":
                lines.append(section.get("content_translated", "") or section.get("content_original", ""))
            else:
                lines.append(f"[ORIGINAL]")
                lines.append(section.get("content_original", ""))
                lines.append(f"[TRANSLATED]")
                lines.append(section.get("content_translated", "") or "[Not translated]")
            lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return output_path


async def export_md(sections: List[Dict[str, Any]], output_path: str, mode: str = "bilingual") -> str:
    """Export sections to Markdown."""
    lines = []
    for section in sections:
        section_type = section.get("section_type", "text")
        if section_type == "heading":
            lines.append(f"\n## {section.get('content_original', '')}\n")
        elif section_type == "table":
            lines.append(section.get("content_original", ""))
            lines.append("")
        else:
            if mode == "original":
                lines.append(section.get("content_original", ""))
            elif mode == "translated":
                lines.append(section.get("content_translated", "") or section.get("content_original", ""))
            else:
                lines.append("> **Original:** " + section.get("content_original", "").replace("\n", "\n> "))
                lines.append("")
                trans = section.get("content_translated", "") or "[Not translated]"
                lines.append("> **Translated:** " + trans.replace("\n", "\n> "))
            lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return output_path
