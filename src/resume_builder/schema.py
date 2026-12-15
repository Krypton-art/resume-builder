"""Validation and normalization for the ResumeDocument v1 contract."""
from __future__ import annotations

import re
import uuid
from copy import deepcopy
from typing import Any

VERSION = 1
MAX_STR = 2048
MAX_SECTION = 50
MAX_BULLETS = 12
MAX_SKILL_ITEMS = 64
MAX_SKILLS = 64
MAX_JD = 20 * 1024
ALLOWED_URL = re.compile(r"^(?:https?://|mailto:)", re.I)
SAFE_FILENAME = re.compile(r"[^A-Za-z0-9 _-]+")
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

ARRAY_KEYS = ("experience", "education", "projects", "skills", "certifications")

DOC_DEFAULTS: dict[str, Any] = {
    "version": VERSION,
    "summary": "",
    "experience": [],
    "education": [],
    "projects": [],
    "skills": [],
    "certifications": [],
}
CONTACT_DEFAULTS = {
    "name": "", "title": "", "email": "", "phone": "", "location": "",
    "linkedin": "", "github": "", "website": "",
}
ENTRY_DEFAULTS: dict[str, dict[str, Any]] = {
    "experience": {
        "id": "", "role": "", "company": "", "location": "",
        "start": "", "end": "", "current": False, "bullets": [],
    },
    "education": {
        "id": "", "degree": "", "institution": "", "location": "",
        "year": "", "gpa": "",
    },
    "projects": {"id": "", "name": "", "link": "", "bullets": []},
    "skills": {"id": "", "category": "Languages", "items": []},
    "certifications": {"id": "", "name": "", "issuer": "", "year": ""},
}
URL_FIELDS = {"linkedin", "github", "website", "link"}


def clean_text(value: Any, *, limit: int = MAX_STR) -> str:
    text = "" if value is None else str(value)
    text = CONTROL_CHARS.sub("", text)
    if len(text) > limit:
        text = text[:limit]
    return text


_BARE_DOMAIN_RE = re.compile(r"^(?:www\.)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:[/?#]\S*)?$")


def safe_url(value: Any) -> str:
    text = clean_text(value).strip()
    if text and ALLOWED_URL.match(text):
        return text
    if text and _BARE_DOMAIN_RE.match(text):
        return f"https://{text}"
    return ""


def _new_id() -> str:
    return str(uuid.uuid4())


def _normalize_entry(section: str, value: Any, used: set[str]) -> dict[str, Any]:
    raw = value if isinstance(value, dict) else {}
    entry = deepcopy(ENTRY_DEFAULTS[section])
    for key in entry:
        if key == "id":
            continue
        if key in {"bullets", "items"}:
            source = raw.get(key)
            if not isinstance(source, list):
                source = []
            limit = MAX_SKILL_ITEMS if key == "items" else MAX_BULLETS
            entry[key] = [clean_text(v) for v in source[:limit]]
            continue
        if key == "current":
            entry[key] = bool(raw.get(key, False))
            continue
        candidate = raw.get(key, "")
        entry[key] = safe_url(candidate) if key in URL_FIELDS else clean_text(candidate)

    entry_id = clean_text(raw.get("id", ""))
    if not entry_id or entry_id in used:
        entry_id = _new_id()
    used.add(entry_id)
    entry["id"] = entry_id
    return entry


def normalize_document(document: Any) -> dict[str, Any]:
    """Coerce arbitrary input to a bounded, safe ResumeDocument v1."""
    raw = document if isinstance(document, dict) else {}
    version = raw.get("version", VERSION)
    if version != VERSION:
        raise ValueError(f"unsupported_version:{version}")

    out = deepcopy(DOC_DEFAULTS)
    out["summary"] = clean_text(raw.get("summary", ""))

    contact_raw = raw.get("contact") if isinstance(raw.get("contact"), dict) else {}
    out["contact"] = {}
    for key, default in CONTACT_DEFAULTS.items():
        candidate = contact_raw.get(key, default)
        out["contact"][key] = safe_url(candidate) if key in URL_FIELDS else clean_text(candidate)

    used: set[str] = set()
    for section in ARRAY_KEYS:
        source = raw.get(section)
        if not isinstance(source, list):
            source = []
        entries = [_normalize_entry(section, item, used) for item in source[:MAX_SECTION]]
        if section == "skills":
            total = 0
            capped: list[dict[str, Any]] = []
            for entry in entries:
                remaining = MAX_SKILLS - total
                if remaining <= 0:
                    break
                entry["items"] = entry["items"][:remaining]
                total += len(entry["items"])
                capped.append(entry)
            entries = capped
        out[section] = entries
    return out


def safe_resume_filename(name: Any) -> str:
    base = SAFE_FILENAME.sub("", clean_text(name, limit=120)).strip()
    base = "_".join(base.split()) if base else "Resume"
    return f"{base}.docx"


def normalize_job_description(value: Any) -> str:
    return clean_text(value, limit=MAX_JD)
