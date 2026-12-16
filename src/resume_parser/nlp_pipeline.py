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
_PHONE_CANDIDATE_RE = re.compile(r"(?<!\w)\+?\(?\d[\d \t().-]{7,24}\d(?!\w)")
_PHONE_DATE_RE = re.compile(
    r"(?:\b(?:19|20)\d{2}[./-]\d{1,2}\b)|(?:\b\d{1,2}[./-](?:19|20)\d{2}\b)"
)
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.I)
_GITHUB_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+/?(?![A-Za-z0-9_/-])",
    re.I,
)
_GITHUB_HANDLE_RE = re.compile(
    r"(?<![\w/])/?github\s*[:/ ]?\s*([A-Za-z0-9][A-Za-z0-9_-]{0,38})(?![\w./-])",
    re.I,
)
_GITHUB_PRODUCTS = {
    "actions", "copilot", "enterprise", "explore", "features", "marketplace",
    "pages", "pricing", "security", "sponsors", "topics", "trending",
}
_PLACE_WORD = r"[A-ZÀ-ÖØ-Þ][\w.'-]*"
_PLACE_CHAIN_RE = re.compile(
    rf"\b(?:{_PLACE_WORD}(?:\s+{_PLACE_WORD})*\s*,\s*)+{_PLACE_WORD}\b"
)
_ANY_PLACE_WORD = r"[^\W\d_][\w.'-]*"
_ANY_PLACE_CHAIN_RE = re.compile(
    rf"\b(?:{_ANY_PLACE_WORD}(?:\s+{_ANY_PLACE_WORD})*\s*,\s*)+{_ANY_PLACE_WORD}\b"
)
_NAME_REJECT_WORDS = {
    "accounting", "administrator", "analyst", "application", "architect",
    "assistant", "associate", "backend", "business", "chief", "cloud",
    "computer", "consultant", "contact", "coordinator", "curriculum", "cv",
    "data", "designer", "developer", "devops", "director", "engineer",
    "engineering", "europass", "executive", "finance", "founder", "freelancer",
    "frontend", "full", "graduate", "head", "human", "information", "intern",
    "junior", "lead", "leader", "learning", "machine", "manager", "marketing",
    "mobile", "objective", "officer", "operations", "owner", "partner",
    "personal", "portfolio", "president", "principal", "product", "professor",
    "profile", "program", "project", "researcher", "resume", "resources",
    "sales", "scientist", "security", "senior", "software", "solutions",
    "specialist", "stack", "staff", "student", "summary", "systems", "teacher",
    "technical", "technology", "vice", "vitae", "web", "web",
}
_LOCATION_REJECT_WORDS = _NAME_REJECT_WORDS | {
    "ai", "amazon", "analytics", "apple", "capgemini", "cognizant",
    "company", "coordinator", "corp", "corporation", "customer", "cybersecurity",
    "deloitte", "facebook", "hybrid", "ibm", "inc", "infosys", "limited",
    "llc", "ltd", "meta", "microsoft", "ml", "netflix", "office", "oracle",
    "remote", "research", "sap", "support", "tcs", "technologies", "wipro",
}
_REGION_CODES = {
    # US states and DC
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS",
    "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY", "DC",
    # Canadian provinces and Australian states
    "AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK",
    "YT", "NSW", "VIC", "QLD", "TAS", "ACT", "SA",
    # Common country abbreviations
    "UK", "US", "USA", "UAE",
}
_REGION_NAMES_LOWER = {
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado",
    "connecticut", "delaware", "florida", "georgia", "hawaii", "idaho",
    "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine",
    "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
    "missouri", "montana", "nebraska", "nevada", "new hampshire", "new jersey",
    "new mexico", "new york", "north carolina", "north dakota", "ohio",
    "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina",
    "south dakota", "tennessee", "texas", "utah", "vermont", "virginia",
    "washington", "west virginia", "wisconsin", "wyoming",
    "district of columbia", "ontario", "quebec", "british columbia", "alberta",
    "manitoba", "saskatchewan", "nova scotia", "new brunswick",
    "newfoundland and labrador", "prince edward island",
    "new south wales", "victoria", "queensland", "tasmania",
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya",
    "mizoram", "nagaland", "odisha", "punjab", "rajasthan", "sikkim",
    "tamil nadu", "telangana", "tripura", "uttar pradesh", "uttarakhand",
    "west bengal", "delhi", "jammu and kashmir", "ladakh", "chandigarh",
    "puducherry", "india", "germany", "united states", "united kingdom",
    "canada", "australia", "singapore", "united arab emirates", "france",
    "spain", "italy", "netherlands", "switzerland", "sweden", "norway",
    "denmark", "finland", "ireland", "portugal", "poland", "belgium",
    "austria", "czech republic", "czechia", "greece", "turkey", "israel",
    "saudi arabia", "qatar", "kuwait", "oman", "bahrain", "south africa",
    "nigeria", "kenya", "egypt", "brazil", "mexico", "argentina", "chile",
    "colombia", "peru", "china", "japan", "south korea", "korea", "taiwan",
    "hong kong", "malaysia", "indonesia", "thailand", "vietnam", "philippines",
    "pakistan", "bangladesh", "sri lanka", "nepal", "new zealand", "russia",
    "ukraine", "romania", "hungary", "england", "scotland", "wales",
    "northern ireland",
}


def _find_phone(header_text: str, full_text: str) -> str | None:
    """Find a phone number in the header first, rejecting date ranges and scores."""
    for text in (header_text, full_text):
        for match in _PHONE_CANDIDATE_RE.finditer(text or ""):
            candidate = match.group(0).strip(" \t\r\n-.")
            digits = re.sub(r"\D", "", candidate)
            if not 10 <= len(digits) <= 15:
                continue
            if _PHONE_DATE_RE.search(candidate):
                continue
            if candidate.startswith("+") or "(" in candidate or any(ch in candidate for ch in " -."):
                return candidate
            if candidate.isdigit() and len(digits) == 10:
                return candidate
    return None


def _looks_like_name(text: str) -> bool:
    text = text.strip()
    words = text.split()
    if not 2 <= len(words) <= 4:
        return False
    if "@" in text or any(ch.isdigit() for ch in text):
        return False
    if not all(ch.isalpha() or ch in " .'-" for ch in text):
        return False
    tokens = [re.sub(r"[^a-z]", "", word.lower()) for word in words]
    return not any(token in _NAME_REJECT_WORDS for token in tokens)


def _name_from_first_line(line: str) -> str | None:
    head = line.split("|")[0].strip()
    comma_parts = [part.strip() for part in head.split(",")]
    if (
        len(comma_parts) == 2
        and all(len(part.split()) == 1 and part.isalpha() for part in comma_parts)
        and not any(part.lower() in _NAME_REJECT_WORDS for part in comma_parts)
    ):
        return f"{comma_parts[1]} {comma_parts[0]}"
    candidate = head.split(",")[0].strip()
    return candidate if _looks_like_name(candidate) else None


def _is_region(part: str) -> bool:
    cleaned = part.strip().rstrip(".")
    if cleaned.replace(".", "").upper() in _REGION_CODES:
        return True
    return cleaned.lower() in _REGION_NAMES_LOWER


def _location_from_segment(segment: str) -> str | None:
    # Prefer capitalized candidates (this also skips PDF glyph debris), then
    # fall back to lowercase headers such as "bengaluru, india".
    for pattern in (_PLACE_CHAIN_RE, _ANY_PLACE_CHAIN_RE):
        for place_m in pattern.finditer(segment):
            parts = [part.strip() for part in place_m.group(0).split(",") if part.strip()]
            if len(parts) < 2:
                continue
            city, region = parts[-2], parts[-1]
            words = re.findall(r"[^\W\d_]+", f"{city} {region}".lower(), re.UNICODE)
            if any(word in _LOCATION_REJECT_WORDS for word in words):
                continue
            if not _is_region(region):
                continue
            normalized_city = city if city[:1].isupper() else city.title()
            normalized_region = region if region[:1].isupper() else region.title()
            return f"{normalized_city}, {normalized_region}"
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


_NLTK_CHECKED = False


def _ensure_nltk_data() -> None:
    """Download NLTK corpora once if missing, so fresh clones behave identically.

    Falls back silently when downloads are unavailable; callers keep their
    existing graceful fallbacks.
    """
    global _NLTK_CHECKED
    if _NLTK_CHECKED:
        return
    _NLTK_CHECKED = True
    packages = (
        ("stopwords", "corpora/stopwords"),
        ("wordnet", "corpora/wordnet"),
        ("punkt_tab", "tokenizers/punkt_tab"),
    )
    for package, resource in packages:
        try:
            nltk.data.find(resource)
        except LookupError:
            try:
                nltk.download(package, quiet=True)
            except Exception:
                pass


@lru_cache(maxsize=1)
def _get_stopwords() -> set[str]:
    _ensure_nltk_data()
    try:
        return set(stopwords.words("english"))
    except LookupError:
        return _FALLBACK_STOPWORDS


@lru_cache(maxsize=1)
def _get_lemmatizer() -> WordNetLemmatizer | None:
    _ensure_nltk_data()
    try:
        lemmatizer = WordNetLemmatizer()
        lemmatizer.lemmatize("running")
        return lemmatizer
    except LookupError:
        return None


def preprocess_text(text: str) -> str:
    """Clean, tokenize, remove stopwords, and lemmatize text using NLTK."""
    _ensure_nltk_data()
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
        name = _name_from_first_line(header_lines[0])
    if not name and header_doc is not None:
        nlp = _get_nlp()
        # Whole-header NER can miss a name after a title line; per-line NER is
        # more reliable for short headers like "Europass Curriculum Vitae".
        for line in header_lines:
            for ent in nlp(line).ents:
                if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                    candidate = ent.text.strip()
                    tokens = [re.sub(r"[^a-z]", "", word.lower()) for word in candidate.split()]
                    if not any(token in _NAME_REJECT_WORDS for token in tokens):
                        name = candidate
                        break
            if name:
                break
        if not name:
            for ent in header_doc.ents:
                if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                    # spaCy sometimes merges the following address line into a name.
                    candidate = ent.text.strip().splitlines()[0].strip()
                    tokens = [re.sub(r"[^a-z]", "", word.lower()) for word in candidate.split()]
                    if not any(token in _NAME_REJECT_WORDS for token in tokens):
                        name = candidate
                        break

    location: str | None = None
    # Location is usually the trailing field of the header, so check the bottom
    # lines and rightmost pipe-separated segments first. Validation rejects roles
    # and companies such as "Software Engineer, Google".
    segments: list[str] = []
    for line in reversed(header_lines):
        segments.extend(reversed(line.split("|")))
    for segment in segments:
        location = _location_from_segment(segment)
        if location:
            break
    if not location and header_doc is not None:
        for ent in header_doc.ents:
            if ent.label_ == "GPE":
                candidate = ent.text.strip()
                words = re.findall(r"[^\W\d_]+", candidate.lower(), re.UNICODE)
                if not any(word in _LOCATION_REJECT_WORDS for word in words):
                    location = candidate
                    break

    github = None
    if header_text:
        header_github_m = _GITHUB_RE.search(header_text)
        if header_github_m:
            github = header_github_m.group(0)
    if not github:
        for line in header_lines:
            handle_m = _GITHUB_HANDLE_RE.search(line)
            if handle_m and handle_m.group(1).lower() not in _GITHUB_PRODUCTS:
                github = f"https://github.com/{handle_m.group(1)}"
                break
    if not github and github_m:
        github = github_m.group(0)

    return {
        "name": name,
        "email": email_m.group(0) if email_m else None,
        "phone": _find_phone(header_text, text),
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


_INSTITUTION_KEYWORDS_RE = re.compile(r"\b(?:university|institute|college|school|academy)\b", re.I)
_INSTITUTION_ABBREV = {
    "aiims", "berkeley", "bits", "brown", "caltech", "cambridge", "columbia",
    "cornell", "dartmouth", "eth", "epfl", "harvard", "iim", "iit", "iiit",
    "iisc", "mit", "nit", "ntu", "nus", "nyu", "oxford", "penn", "princeton",
    "stanford", "ucl", "ucla", "upenn", "yale",
}


def _is_institution(text: str) -> bool:
    """Return True for an institution name, never for a degree title itself."""
    if not text or _DEGREE_RE.search(text):
        return False
    if _INSTITUTION_KEYWORDS_RE.search(text):
        return True
    tokens = {token.lower() for token in re.findall(r"[A-Za-z]+", text)}
    return bool(tokens & _INSTITUTION_ABBREV)


def _institution_from_line(line: str, nlp) -> str | None:
    parts = [part.strip() for part in re.split(r"[,|]", line) if part.strip()]
    for part in parts:
        cleaned = re.sub(r"\(\d{4}\)", "", part).strip()
        if _is_institution(cleaned):
            return cleaned

    # NER fallback is deliberately narrow: only on degree-bearing lines, only
    # when an ORG entity matches the whole part, so coursework lists like
    # "Data Structures & Algorithms" are not mistaken for institutions.
    if not _DEGREE_RE.search(line):
        return None
    orgs = [ent.text.strip() for ent in nlp(line).ents if ent.label_ == "ORG"]
    for part in parts:
        if _DEGREE_RE.search(part):
            continue
        cleaned = re.sub(r"\(\d{4}\)", "", part).strip()
        for org in orgs:
            if not org or org.lower() != cleaned.lower() or _DEGREE_RE.search(org):
                continue
            if len(org.split()) >= 2 or (org[:1].isupper() and not org.isupper()):
                return cleaned
    return None


def _extract_education(edu_lines: list[str], full_text: str) -> list[dict[str, str | None]]:
    nlp = _get_nlp()
    if edu_lines:
        lines = list(edu_lines)
    else:
        all_lines = [line.strip() for line in full_text.splitlines() if line.strip()]
        lines = [
            line for line in all_lines
            if (
                _DEGREE_RE.search(line)
                or _GPA_RE.search(line)
                or line.lower().startswith(("cgpa", "gpa", "percentage"))
                or any(
                    _is_institution(re.sub(r"\(\d{4}\)", "", part).strip())
                    for part in re.split(r"[,|]", line)
                )
            )
            and len(line) <= 120
            and not line.startswith(("-", "•", "*"))
        ]

    # Degree and institution lines form one qualification, in either order,
    # possibly with intervening lines such as "Expected June 2026". Trailing
    # detail lines (CGPA, percentages) attach to the preceding entry.
    def _is_detail_line(text: str) -> bool:
        return bool(_GPA_RE.search(text)) or text.lower().startswith(
            ("cgpa", "gpa", "percentage")
        )

    merged: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        degree = _DEGREE_RE.search(line)
        institution = _institution_from_line(line, nlp)
        paired_to: int | None = None
        partners = range(index + 1, min(index + 3, len(lines)))
        if not institution and (degree or _YEAR_RE.search(line)):
            for j in partners:
                if _institution_from_line(lines[j], nlp) and not _DEGREE_RE.search(lines[j]):
                    paired_to = j
                    break
        elif institution and not degree:
            for j in partners:
                if _DEGREE_RE.search(lines[j]) and not _institution_from_line(lines[j], nlp):
                    paired_to = j
                    break
        if paired_to is not None:
            merged.append(", ".join(lines[index:paired_to + 1]))
            index = paired_to + 1
            continue
        if merged and _is_detail_line(line) and not degree and not institution:
            merged[-1] = f"{merged[-1]}, {line}"
        else:
            merged.append(line)
        index += 1

    results: list[dict[str, str | None]] = []
    for line in merged:
        deg_m = _DEGREE_RE.search(line)
        year_m = _YEAR_RE.search(line)
        gpa_m = _GPA_RE.search(line)
        institution = _institution_from_line(line, nlp)
        if not deg_m and not institution:
            continue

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
        if line.startswith(("-", "•", "*", "�", "·", "●", "◦", "▪")):
            bullet = line.lstrip("-•*�·●◦▪ ").strip()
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


def _extract_summary(summary_lines: list[str]) -> str:
    return " ".join(" ".join(summary_lines).split())


_PROJECT_LINK_RE = re.compile(
    r"((?:https?://[^\s|]+)|(?:(?:www\.)?[\w.-]+\.[a-z]{2,}/[^\s|]*))", re.I
)


_BULLET_PREFIXES = "-•*�·●◦▪"


def _bullet_text(line: str) -> str | None:
    """Return bullet text when a line starts with a bullet glyph, else None."""
    if line and line[0] in _BULLET_PREFIXES:
        return line.lstrip(_BULLET_PREFIXES + " ").strip()
    return None


def _parse_project_title(line: str) -> tuple[str, str]:
    name = line
    link = ""
    parts = re.split(r"\s*(?:\||—|–)\s*|\s-\s+", line, maxsplit=1)
    if len(parts) == 2:
        name = parts[0].strip()
        link_m = _PROJECT_LINK_RE.search(parts[1])
        if link_m:
            link = link_m.group(1).rstrip(".,)\"'")
            if not link.lower().startswith(("http://", "https://")):
                link = f"https://{link}"
    return name.strip(), link


def _is_project_title(line: str, previous_bullet: str) -> bool:
    if "|" in line:
        return True
    if len(line) > 3 and line.isupper():
        return True
    return bool(
        previous_bullet.rstrip().endswith((".", "!", "?"))
        and line[:1].isupper()
        and len(line.split()) <= 9
    )


def _extract_projects(project_lines: list[str]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw_line in project_lines:
        line = raw_line.strip()
        if not line:
            continue
        bullet = _bullet_text(line)
        if bullet is not None:
            if bullet and current is not None:
                current["bullets"].append(bullet)
            continue

        name, link = _parse_project_title(line)
        if current is None:
            current = {"name": name, "link": link, "bullets": []}
            entries.append(current)
        elif not current["bullets"]:
            # Wrapped titles: consecutive non-bullet lines before any bullet
            # belong to the same project.
            current["name"] = f"{current['name']} {name}".strip()
            if link and not current["link"]:
                current["link"] = link
        elif _is_project_title(line, current["bullets"][-1]):
            current = {"name": name, "link": link, "bullets": []}
            entries.append(current)
        else:
            # Wrapped bullet continuation joins the previous bullet.
            current["bullets"][-1] = f"{current['bullets'][-1]} {line}".strip()
    return entries


def _extract_certifications(cert_lines: list[str]) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    for raw_line in cert_lines:
        line = raw_line.strip().lstrip("-•* ").strip()
        if not line:
            continue
        years = _YEAR_RE.findall(line)
        year = years[-1] if years else ""
        cleaned = re.sub(r"\(?\b(?:19|20)\d{2}\)?", "", line)
        cleaned = " ".join(cleaned.split()).strip(" |-–—")
        name = cleaned
        issuer = ""
        # "Name: Issuer (year) | Description" format: head before the pipe.
        head = cleaned.split("|")[0].strip(" |-–—")
        if ":" in head:
            name, issuer = (part.strip() for part in head.split(":", 1))
        else:
            sep_m = re.search(r"\s+(?:[-|–—]\s+|by\s+)", head)
            if sep_m:
                candidate_name = head[:sep_m.start()].strip()
                candidate_issuer = head[sep_m.end():].strip(" |-–—")
                # Long comma lists after the separator are descriptions, not issuers.
                if candidate_issuer and "," not in candidate_issuer and len(candidate_issuer.split()) <= 5:
                    name = candidate_name
                    issuer = candidate_issuer
                else:
                    name = head
            else:
                name = head
        if name:
            results.append({"name": name, "issuer": issuer, "year": year})
    return results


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
    summary = _extract_summary(sections.get("summary", []))
    projects = _extract_projects(sections.get("projects", []))
    certifications = _extract_certifications(sections.get("certifications", []))
    entities = _extract_entities(doc)

    return {
        "contact": contact,
        "summary": summary,
        "skills": skills,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "entities": entities,
        "sections_detected": [k for k, v in sections.items() if v and k != "header"],
        "word_count": len(text.split()),
    }
