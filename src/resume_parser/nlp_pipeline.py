"""NLP pipeline using NLTK and spaCy for preprocessing, NER, and structured resume parsing."""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import nltk
import spacy
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from spacy.matcher import PhraseMatcher

from resume_parser.taxonomy import ALIASES, SKILL_TAXONOMY

# Point NLTK to workspace-local .nltk_data when present
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_LOCAL_NLTK_DATA = _PROJECT_ROOT / ".nltk_data"
if _LOCAL_NLTK_DATA.is_dir() and str(_LOCAL_NLTK_DATA) not in nltk.data.path:
    nltk.data.path.insert(0, str(_LOCAL_NLTK_DATA))

_ALL_SKILLS_LOWER = ALIASES

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_CANDIDATE_RE = re.compile(r"\+?\(?\d[\d\s().-]{7,24}\d")
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.I)
_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", re.I)
_GITHUB_HANDLE_RE = re.compile(
    r"(?<![\w/])/?github\s*[:/ ]?\s*([A-Za-z0-9][A-Za-z0-9_-]{0,38})(?![\w./-])",
    re.I,
)
_PLACE_WORD = r"[A-ZÀ-ÖØ-Þ][\w.'-]*"
_PLACE_CHAIN_RE = re.compile(
    rf"\b(?:{_PLACE_WORD}(?:\s+{_PLACE_WORD})*\s*,\s*)+{_PLACE_WORD}\b"
)
_NON_NAME_HEADERS = {
    "resume", "curriculum vitae", "cv", "profile", "summary",
    "objective", "professional summary", "software engineer",
    "data scientist", "web developer", "engineer", "developer", "manager",
}


def _find_phone(text: str) -> str | None:
    """Find an international phone number without matching bare years or scores."""
    for match in _PHONE_CANDIDATE_RE.finditer(text):
        candidate = match.group(0).strip(" \t\r\n-.")
        digits = re.sub(r"\D", "", candidate)
        if not 10 <= len(digits) <= 15:
            continue
        if candidate.startswith("+") or "(" in candidate or any(ch in candidate for ch in " -."):
            return candidate
    return None

_SECTION_HEADERS = {
    "summary": {"summary", "profile", "objective", "about", "professional summary"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "skills & tools"},
    "experience": {"experience", "work experience", "employment", "professional experience"},
    "education": {"education", "academic background", "academics", "qualifications"},
    "projects": {"projects", "key projects", "selected projects"},
    "certifications": {"certifications", "licenses", "awards"},
}

_DEGREE_RE = re.compile(
    r"\b(?:Ph\.?D\.?|M\.?S\.?|M\.?Tech\.?|M\.?B\.?A\.?|M\.?Des\.?|B\.?S\.?|B\.?A\.?|B\.?Tech\.?|B\.?E\.?|B\.?Des\.?|B\.?F\.?A\.?|Bachelor(?:'s)?|Master(?:'s)?|Doctorate)\b[^,\n|]*",
    re.I,
)
_YEAR_RANGE_RE = re.compile(r"\b(19\d{2}|20\d{2})\s*[-–—to]+\s*(Present|Current|19\d{2}|20\d{2})\b", re.I)
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
_GPA_RE = re.compile(r"\bC?GPA\s*[:=]?\s*(\d\.\d{1,2}(?:\s*/\s*\d{1,3}(?:\.\d{1,2})?)?)", re.I)

_FALLBACK_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "were", "with",
}


@lru_cache(maxsize=1)
def _get_nlp():
    """Load spaCy English model with graceful fallback to blank pipeline."""
    model_name = os.environ.get("SPACY_MODEL", "en_core_web_sm")
    try:
        return spacy.load(model_name)
    except OSError:
        return spacy.blank("en")


@lru_cache(maxsize=1)
def _get_skill_matcher() -> PhraseMatcher:
    nlp = _get_nlp()
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(skill) for skill in _ALL_SKILLS_LOWER]
    matcher.add("SKILLS", patterns)
    return matcher


@lru_cache(maxsize=1)
def _get_stopwords() -> set[str]:
    try:
        return set(stopwords.words("english"))
    except LookupError:
        return _FALLBACK_STOPWORDS


@lru_cache(maxsize=1)
def _get_lemmatizer() -> WordNetLemmatizer | None:
    try:
        lemmatizer = WordNetLemmatizer()
        lemmatizer.lemmatize("running")
        return lemmatizer
    except LookupError:
        return None


def preprocess_text(text: str) -> str:
    """Clean, tokenize, remove stopwords, and lemmatize text using NLTK."""
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"\S+@\S+", " ", cleaned)
    cleaned = re.sub(r"[^A-Za-z0-9+#./\s-]", " ", cleaned)

    try:
        tokens = word_tokenize(cleaned.lower())
    except LookupError:
        tokens = re.findall(r"[a-z0-9+#./-]+", cleaned.lower())

    stop_words = _get_stopwords()
    lemmatizer = _get_lemmatizer()
    processed: list[str] = []
    for tok in tokens:
        tok = tok.strip(".-/")
        if len(tok) < 2 or tok in stop_words or tok.isdigit():
            continue
        if lemmatizer is not None:
            tok = lemmatizer.lemmatize(tok)
        processed.append(tok)
    return " ".join(processed)


def _split_sections(text: str) -> dict[str, list[str]]:
    """Segment resume text into canonical sections based on uppercase/header lines."""
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        normalized = re.sub(r"[:\-–—_]+$", "", line).strip().lower()
        matched_section = None
        if len(normalized) <= 40:
            for canon, aliases in _SECTION_HEADERS.items():
                if normalized in aliases:
                    matched_section = canon
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def _extract_contact(text: str, header_lines: list[str]) -> dict[str, str | None]:
    email_m = _EMAIL_RE.search(text)
    linkedin_m = _LINKEDIN_RE.search(text)
    github_m = _GITHUB_RE.search(text)

    # Contact details belong to the header, not to arbitrary body text. NER over
    # the whole document routinely mislabels section content as PERSON/GPE.
    header_text = "\n".join(header_lines)
    header_doc = _get_nlp()(header_text) if header_text else None

    name: str | None = None
    if header_lines:
        first_line = header_lines[0].split("|")[0].split(",")[0].strip()
        words = first_line.split()
        if (
            2 <= len(words) <= 4
            and first_line.lower() not in _NON_NAME_HEADERS
            and "@" not in first_line
            and not any(ch.isdigit() for ch in first_line)
            and all(ch.isalpha() or ch in " .'-" for ch in first_line)
        ):
            name = first_line
    if not name and header_doc is not None:
        for ent in header_doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                # spaCy sometimes merges the following address line into a name.
                name = ent.text.strip().splitlines()[0].strip()
                break

    location: str | None = None
    # Location is usually the trailing field after a "|". Scan those first so a
    # role like "Data Scientist, ML Engineer | Bengaluru, India" cannot win.
    segments: list[str] = []
    for index, line in enumerate(header_lines):
        parts = line.split("|")
        if index == 0:
            segments.extend(parts[1:])
        else:
            segments.extend(reversed(parts))
    for segment in segments:
        place_m = _PLACE_CHAIN_RE.search(segment)
        if not place_m:
            continue
        parts = [part.strip() for part in place_m.group(0).split(",")]
        chosen = parts[-2:]
        if len(chosen) == 2 and all(part and (part.istitle() or part.isupper()) for part in chosen):
            # Skip a street prefix: "14 Oak Street, Austin, TX" -> "Austin, TX".
            location = ", ".join(chosen)
            break
    if not location and header_doc is not None:
        for ent in header_doc.ents:
            if ent.label_ == "GPE":
                location = ent.text.strip()
                break

    github = github_m.group(0) if github_m else None
    if not github:
        for line in header_lines:
            handle_m = _GITHUB_HANDLE_RE.search(line)
            if handle_m:
                github = f"https://github.com/{handle_m.group(1)}"
                break

    return {
        "name": name,
        "email": email_m.group(0) if email_m else None,
        "phone": _find_phone(text),
        "linkedin": linkedin_m.group(0) if linkedin_m else None,
        "github": github,
        "location": location,
    }


def _extract_skills(doc, raw_text: str) -> dict[str, Any]:
    matcher = _get_skill_matcher()
    found_keys: set[str] = set()
    for _, start, end in matcher(doc):
        span_text = doc[start:end].text.lower()
        if span_text in _ALL_SKILLS_LOWER:
            found_keys.add(span_text)

    # Boundary-safe regex pass for symbols/tokens like C++, C#, CI/CD, Node.js
    text_lower = raw_text.lower()
    for key in _ALL_SKILLS_LOWER:
        if key in found_keys:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found_keys.add(key)

    by_category: dict[str, list[str]] = {}
    all_skills: list[str] = []
    for key in sorted(found_keys):
        cat, canonical = _ALL_SKILLS_LOWER[key]
        by_category.setdefault(cat, []).append(canonical)
        all_skills.append(canonical)

    return {
        "all": sorted(all_skills),
        "by_category": by_category,
        "count": len(all_skills),
    }


_INSTITUTION_KEYWORDS = ("university", "institute", "college", "school", "academy")


def _is_institution(text: str) -> bool:
    return any(keyword in text.lower() for keyword in _INSTITUTION_KEYWORDS)


def _extract_education(edu_lines: list[str], full_text: str) -> list[dict[str, str | None]]:
    lines = edu_lines if edu_lines else [
        line.strip() for line in full_text.splitlines() if _DEGREE_RE.search(line)
    ]

    # A degree line followed by an institution line is one qualification.
    merged: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if index + 1 < len(lines) and not _is_institution(line) and _is_institution(lines[index + 1]):
            merged.append(f"{line}, {lines[index + 1]}")
            index += 2
        else:
            merged.append(line)
            index += 1

    results: list[dict[str, str | None]] = []
    nlp = _get_nlp()
    for line in merged:
        deg_m = _DEGREE_RE.search(line)
        year_m = _YEAR_RE.search(line)
        gpa_m = _GPA_RE.search(line)
        if not deg_m and not _is_institution(line):
            continue

        institution: str | None = None
        for part in re.split(r"[,|]", line):
            if _is_institution(part):
                institution = re.sub(r"\(\d{4}\)", "", part).strip()
                break
        if not institution:
            for ent in nlp(line).ents:
                if ent.label_ == "ORG" and _is_institution(ent.text):
                    institution = ent.text.strip()
                    break

        results.append({
            "degree": deg_m.group(0).strip() if deg_m else None,
            "institution": institution,
            "year": year_m.group(1) if year_m else None,
            "gpa": gpa_m.group(1) if gpa_m else None,
            "raw": line,
        })
    return results


def _extract_experience(exp_lines: list[str], full_text: str) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    current_entry: dict[str, Any] | None = None
    total_years = 0
    current_year = 2026

    lines = exp_lines if exp_lines else []
    for line in lines:
        if line.startswith(("-", "•", "*")):
            bullet = line.lstrip("-•* ").strip()
            if current_entry is not None:
                current_entry["bullets"].append(bullet)
            continue

        range_m = _YEAR_RANGE_RE.search(line)
        if range_m or "—" in line or " - " in line or "|" in line:
            if current_entry is not None:
                entries.append(current_entry)
            dates = range_m.group(0) if range_m else None
            if range_m:
                start_y = int(range_m.group(1))
                end_raw = range_m.group(2).lower()
                end_y = current_year if end_raw in {"present", "current"} else int(end_raw)
                total_years += max(0, end_y - start_y)

            title_part = _YEAR_RANGE_RE.sub("", line).strip(" ()|-–—")
            role = title_part
            company = None
            for sep in (" — ", " - ", " | ", " at "):
                if sep in title_part:
                    role, company = [p.strip() for p in title_part.split(sep, 1)]
                    break
            current_entry = {
                "role": role or None,
                "company": company,
                "dates": dates,
                "bullets": [],
            }
        elif current_entry is not None:
            current_entry["bullets"].append(line)

    if current_entry is not None:
        entries.append(current_entry)

    # Fallback: scan full text for experience year ranges if no section lines matched
    if total_years == 0:
        for m in _YEAR_RANGE_RE.finditer(full_text):
            start_y = int(m.group(1))
            end_raw = m.group(2).lower()
            end_y = current_year if end_raw in {"present", "current"} else int(end_raw)
            total_years += max(0, end_y - start_y)

    return {
        "entries": entries,
        "estimated_years": total_years,
    }


def _extract_entities(doc) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {"PERSON": [], "ORG": [], "GPE": [], "DATE": []}
    seen: dict[str, set[str]] = {k: set() for k in grouped}
    for ent in doc.ents:
        if ent.label_ in grouped:
            val = ent.text.strip()
            if val and val not in seen[ent.label_]:
                seen[ent.label_].add(val)
                grouped[ent.label_].append(val)
    return grouped


def parse_resume(text: str) -> dict[str, Any]:
    """Run NLTK + spaCy NLP extraction over resume text."""
    nlp = _get_nlp()
    doc = nlp(text)
    sections = _split_sections(text)

    contact = _extract_contact(text, sections.get("header", []))
    skills = _extract_skills(doc, text)
    education = _extract_education(sections.get("education", []), text)
    experience = _extract_experience(sections.get("experience", []), text)
    entities = _extract_entities(doc)

    return {
        "contact": contact,
        "skills": skills,
        "education": education,
        "experience": experience,
        "entities": entities,
        "sections_detected": [k for k, v in sections.items() if v and k != "header"],
        "word_count": len(text.split()),
    }
