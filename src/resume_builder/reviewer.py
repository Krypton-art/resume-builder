"""Deterministic resume review: keyword match, heuristic rules, weighted score."""
from __future__ import annotations

import re
from typing import Any

from resume_builder.schema import normalize_job_description, normalize_document
from resume_builder.taxonomy import ALIASES, SKILL_TAXONOMY

WEAK_BULLET = re.compile(r"^(responsible|helped|worked|assisted|involved)\b", re.I)
ACTION_VERB = re.compile(
    r"^(built|led|designed|created|implemented|developed|launched|improved|"
    r"optimized|delivered|configured|automated|trained|analyzed|managed|shipped)\b",
    re.I,
)
STOPWORDS = set("""a about after all also an and any are as at be been before being between both but by can
could did do does doing for from had has have having he her here hers herself him himself his how i if in
into is it its itself just least less more most must my myself need no nor not of off on once only or other
our ours ourselves out over own same she should so some such than that the their theirs them themselves then
there these they this those through to too under until up very was we were what when where which while who
whom why will with would you your yours yourself yourselves""".split())

METRIC_RE = re.compile(r"\d|%|\$|€|£|₹")


def _tokens(text: str) -> set[str]:
    return set(_token_sequence(text))


def _token_sequence(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in re.findall(r"[a-z0-9+#./-]+", text.lower()):
        token = raw.strip("./-")
        if len(token) > 2 and token not in STOPWORDS:
            tokens.append(token)
    return tokens


def _phrases(jd: str, resume_text: str) -> dict[str, Any]:
    """Match 2-3 word JD phrases against the resume, beyond single tokens."""
    jd_sequence = _token_sequence(jd)
    seen: set[str] = set()
    phrases: list[str] = []
    for size in (2, 3):
        for start in range(len(jd_sequence) - size + 1):
            phrase = " ".join(jd_sequence[start:start + size])
            if phrase not in seen:
                seen.add(phrase)
                phrases.append(phrase)
    if not phrases:
        return {"matched": [], "missing": [], "score": None}

    padded = " " + " ".join(_token_sequence(resume_text)) + " "
    matched = {phrase for phrase in phrases if f" {phrase} " in padded}
    return {
        "matched": sorted(matched),
        "missing": sorted(seen - matched),
        "score": round(100 * len(matched) / len(phrases), 1),
    }


def _resume_text(doc: dict[str, Any]) -> str:
    parts = [doc["summary"], *[e["role"] for e in doc["experience"]]]
    for section in ("experience", "projects"):
        for entry in doc[section]:
            parts.extend(entry.get("bullets", []))
    for entry in doc["skills"]:
        parts.extend(entry["items"])
    return " ".join(str(p) for p in parts)


def _keywords(jd: str, doc: dict[str, Any]) -> dict[str, Any] | None:
    if not jd.strip():
        return None
    jd_tokens = _tokens(jd)
    resume_text = _resume_text(doc)
    resume_tokens = _tokens(resume_text)
    matched: set[str] = set()
    missing: set[str] = set()
    for token in jd_tokens:
        canonical = ALIASES.get(token)
        label = canonical[1] if canonical else token
        if token in resume_tokens or (canonical and canonical[1].lower() in resume_tokens):
            matched.add(label)
        else:
            missing.add(label)
    total = len(matched) + len(missing)
    token_score = round(100 * len(matched) / total, 1) if total else 100.0
    phrases = _phrases(jd, resume_text)
    if phrases["score"] is None:
        score = token_score
    else:
        score = round(0.7 * token_score + 0.3 * phrases["score"], 1)
    return {
        "score": score,
        "matched": sorted(matched),
        "missing": sorted(missing),
        "phrases": phrases,
    }


def _issues(doc: dict[str, Any]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if not doc["contact"]["email"]:
        issues.append({"rule": "missing_email", "severity": "warn", "path": "contact.email", "message": "Add an email address."})
    if not doc["summary"].strip():
        issues.append({"rule": "missing_summary", "severity": "warn", "path": "summary", "message": "Add a short professional summary."})
    for exp in doc["experience"]:
        for i, bullet in enumerate(exp.get("bullets", [])):
            if not bullet.strip():
                continue
            path = f"experience.{exp['id']}.bullets.{i}"
            if WEAK_BULLET.match(bullet):
                issues.append({"rule": "weak_bullet_start", "severity": "warn", "path": path, "message": "Start this bullet with an action verb."})
            elif not ACTION_VERB.match(bullet) and not re.match(r"^[A-Z]", bullet):
                issues.append({"rule": "bullet_needs_strong_start", "severity": "info", "path": path, "message": "Consider starting this bullet with an action verb."})
            if not METRIC_RE.search(bullet):
                issues.append({"rule": "unquantified_bullet", "severity": "info", "path": path, "message": "Add a number (%, $, time, or scale) to show impact."})
    for project in doc.get("projects", []):
        for i, bullet in enumerate(project.get("bullets", [])):
            if bullet.strip() and not METRIC_RE.search(bullet):
                issues.append({
                    "rule": "unquantified_bullet",
                    "severity": "info",
                    "path": f"projects.{project.get('id', '')}.bullets.{i}",
                    "message": "Add a number (%, $, time, or scale) to show impact.",
                })
    return issues


def _scores(doc: dict[str, Any], keywords: dict[str, Any] | None, issues: list[dict[str, str]]) -> dict[str, float]:
    bullets: list[str] = []
    for section in ("experience", "projects"):
        for entry in doc[section]:
            bullets.extend(b for b in entry.get("bullets", []) if b.strip())
    if bullets:
        action_score = 100.0 if all(ACTION_VERB.match(b) for b in bullets) else 60.0
        metric_score = 100.0 * sum(1 for b in bullets if METRIC_RE.search(b)) / len(bullets)
        bullet_score = 0.65 * action_score + 0.35 * metric_score
    else:
        bullet_score = 20.0
    completeness_fields = [
        doc["contact"]["name"], doc["contact"]["email"], doc["summary"],
        doc["experience"], doc["education"], doc["skills"],
    ]
    filled = sum(1 for value in completeness_fields if value)
    completeness = 100.0 * filled / len(completeness_fields)
    contact_fields = [doc["contact"][key] for key in ("name", "email", "phone", "location")]
    contact_score = 100.0 * sum(1 for value in contact_fields if str(value).strip()) / len(contact_fields)
    issue_penalty = min(20.0, 2.0 * sum(1 for issue in issues if issue["severity"] == "warn"))
    base = {
        "bullets": max(0.0, bullet_score - issue_penalty),
        "completeness": completeness,
        "contact": contact_score,
    }
    if keywords is None:
        weighted = 0.5 * base["bullets"] + (1 / 3) * base["completeness"] + (1 / 6) * base["contact"]
    else:
        weighted = (
            0.4 * keywords["score"]
            + 0.3 * base["bullets"]
            + 0.2 * base["completeness"]
            + 0.1 * base["contact"]
        )
    return {"score": round(weighted, 1), "dimensions": {**base, **({"keywords": keywords["score"]} if keywords else {})}}


def review_document(document: Any, job_description: Any = None) -> dict[str, Any]:
    doc = normalize_document(document)
    jd = normalize_job_description(job_description or "")
    keywords = _keywords(jd, doc)
    issues = _issues(doc)
    scores = _scores(doc, keywords, issues)
    counts = {
        "experiences": len(doc["experience"]),
        "education": len(doc["education"]),
        "projects": len(doc["projects"]),
        "skills": sum(len(entry["items"]) for entry in doc["skills"]),
        "issues": len(issues),
    }
    return {
        "score": scores["score"],
        "dimensions": scores["dimensions"],
        "keywordMatch": keywords,
        "issues": issues,
        "counts": counts,
    }


def taxonomy_payload() -> dict[str, Any]:
    return {
        "categories": SKILL_TAXONOMY,
        "aliases": {key: value[1] for key, value in ALIASES.items()},
        "version": 1,
    }
