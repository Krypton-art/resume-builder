"""Render a normalized ResumeDocument to DOCX bytes."""
from __future__ import annotations

import io
from typing import Any

from docx import Document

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


def _contact_line(contact: dict[str, Any]) -> str:
    values = [
        contact.get("title", ""), contact.get("email", ""), contact.get("phone", ""),
        contact.get("location", ""), contact.get("linkedin", ""),
        contact.get("github", ""), contact.get("website", ""),
    ]
    return " | ".join(str(v).strip() for v in values if str(v).strip())


def _add_section(doc: Document, entries: list[dict[str, Any]], formatter):
    for entry in entries:
        formatter(doc, entry)


def build_docx(document: Any) -> bytes:
    data = normalize_document(document)
    doc = Document()
    doc.add_heading(data["contact"]["name"] or "Resume", level=0)
    contact_line = _contact_line(data["contact"])
    if contact_line:
        doc.add_paragraph(contact_line)

    def summary(target, _entry):
        target.add_heading("SUMMARY", level=1)
        target.add_paragraph(data["summary"])

    def experience(target, entry):
        line = " - ".join(v for v in (entry["role"], entry["company"], entry["location"]) if v)
        if line:
            target.add_paragraph(line)
        dates = " - ".join(v for v in (entry["start"], entry["end"]) if v)
        if dates:
            target.add_paragraph(dates)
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
        line = " - ".join(v for v in (entry["name"], entry["link"]) if v)
        if line:
            target.add_paragraph(line)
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

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
