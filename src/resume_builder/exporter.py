"""Render a normalized ResumeDocument to DOCX bytes."""
from __future__ import annotations

import io
from typing import Any

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from resume_builder.schema import normalize_document, safe_resume_filename

SECTION_TITLES = [
    ("summary", "SUMMARY"),
    ("experience", "EXPERIENCE"),
    ("education", "EDUCATION"),
    ("projects", "PROJECTS"),
    ("skills", "SKILLS"),
    ("certifications", "CERTIFICATIONS"),
]


def export_filename(name: Any) -> str:
    return safe_resume_filename(name)


def _add_hyperlink(paragraph, url: str, text: str) -> None:
    """Append a styled external hyperlink run to a paragraph."""
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    r_pr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)
    run.append(r_pr)

    text_el = OxmlElement("w:t")
    text_el.text = text
    run.append(text_el)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _add_contact_line(doc: Document, contact: dict[str, Any]) -> bool:
    """Render the contact line, linking email/LinkedIn/GitHub/website."""
    segments: list[tuple[str, str]] = []  # (display text, url or "")
    title = str(contact.get("title", "")).strip()
    if title:
        segments.append((title, ""))
    email = str(contact.get("email", "")).strip()
    if email:
        mailto = f"mailto:{email}" if "@" in email and " " not in email else ""
        segments.append((email, mailto))
    for key in ("phone", "location"):
        value = str(contact.get(key, "")).strip()
        if value:
            segments.append((value, ""))
    for key in ("linkedin", "github", "website"):
        value = str(contact.get(key, "")).strip()
        if value:
            segments.append((value, value))

    if not segments:
        return False
    paragraph = doc.add_paragraph()
    for index, (text, url) in enumerate(segments):
        if index:
            paragraph.add_run(" | ")
        if url:
            _add_hyperlink(paragraph, url, text)
        else:
            paragraph.add_run(text)
    return True


def _add_section(doc: Document, entries: list[dict[str, Any]], formatter):
    for entry in entries:
        formatter(doc, entry)


def _apply_template_styling(doc: Document, accent: RGBColor, ink: RGBColor, name_size: int, heading_size: int) -> None:
    """Style name/headings/body runs to mirror the on-screen paper."""
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = ink
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.05
    for paragraph in doc.paragraphs:
        style_name = paragraph.style.name if paragraph.style else ""
        for run in paragraph.runs:
            run.font.name = "Calibri"
            if style_name == "Title":
                run.font.size = Pt(name_size)
                run.font.color.rgb = ink
                run.bold = True
            elif style_name == "Heading 1":
                run.font.size = Pt(heading_size)
                run.font.color.rgb = accent
                run.bold = True


def _apply_modern_styling(doc: Document) -> None:
    """Restyle headings/margins for the Modern template (text parity unchanged)."""
    section = doc.sections[0]
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.6)
    section.right_margin = Inches(0.6)
    _apply_template_styling(
        doc,
        accent=RGBColor(0x1D, 0x5F, 0xD8),
        ink=RGBColor(0x16, 0x28, 0x3F),
        name_size=26,
        heading_size=13,
    )


def build_docx(document: Any, template: Any = "classic") -> bytes:
    template_name = str(template or "classic").lower()
    if template_name not in {"classic", "modern"}:
        template_name = "classic"
    data = normalize_document(document)
    doc = Document()
    doc.add_heading(data["contact"]["name"] or "Resume", level=0)
    _add_contact_line(doc, data["contact"])

    def summary(target, _entry):
        target.add_heading("SUMMARY", level=1)
        target.add_paragraph(data["summary"])

    def experience(target, entry):
        parts = [v for v in (entry["role"], entry["company"], entry["location"]) if v]
        dates = " - ".join(v for v in (entry["start"], entry["end"]) if v)
        if parts or dates:
            paragraph = target.add_paragraph()
            if parts:
                role_run = paragraph.add_run(parts[0])
                role_run.bold = True
                if len(parts) > 1:
                    paragraph.add_run(" | " + " | ".join(parts[1:]))
            if dates:
                if parts:
                    paragraph.add_run("\t")
                    paragraph.paragraph_format.tab_stops.add_tab_stop(
                        Inches(6.5), WD_TAB_ALIGNMENT.RIGHT
                    )
                paragraph.add_run(dates)
        for bullet in entry["bullets"]:
            if bullet.strip():
                target.add_paragraph(bullet, style="List Bullet")

    def education(target, entry):
        line = " - ".join(
            v for v in (entry["degree"], entry["institution"], entry["location"], entry["year"], entry["gpa"]) if v
        )
        if line:
            target.add_paragraph(line)

    def projects(target, entry):
        if entry["name"] or entry["link"]:
            paragraph = target.add_paragraph()
            if entry["name"]:
                name_run = paragraph.add_run(entry["name"])
                name_run.bold = True
            if entry["link"]:
                if entry["name"]:
                    paragraph.add_run(" - ")
                _add_hyperlink(paragraph, entry["link"], entry["link"])
        for bullet in entry["bullets"]:
            if bullet.strip():
                target.add_paragraph(bullet, style="List Bullet")

    def skills(target, entry):
        items = ", ".join(i for i in entry["items"] if i.strip())
        if items:
            target.add_paragraph(f"{entry['category']}: {items}")

    def certifications(target, entry):
        line = " - ".join(v for v in (entry["name"], entry["issuer"], entry["year"]) if v)
        if line:
            target.add_paragraph(line)

    formatters = {
        "experience": experience, "education": education, "projects": projects,
        "skills": skills, "certifications": certifications,
    }
    for key, title in SECTION_TITLES:
        if key == "summary":
            if data["summary"].strip():
                summary(doc, None)
            continue
        if data[key]:
            doc.add_heading(title, level=1)
            _add_section(doc, data[key], formatters[key])

    if template_name == "modern":
        _apply_modern_styling(doc)
    else:
        _apply_template_styling(
            doc,
            accent=RGBColor(0x0F, 0x76, 0x6E),
            ink=RGBColor(0x1C, 0x2A, 0x3D),
            name_size=22,
            heading_size=11,
        )

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
