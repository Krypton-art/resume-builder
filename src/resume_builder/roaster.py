"""Deterministic resume roaster: turns real review findings into playful burns.

No LLM, no randomness, no network: a roast is a pure function of the document
and optional job description, and every burn pairs a joke with a concrete fix.
"""
from __future__ import annotations

import re
from typing import Any

from resume_builder.reviewer import WEAK_BULLET, review_document
from resume_builder.schema import normalize_document, normalize_job_description

BUZZWORDS = re.compile(
    r"\b(passionate|results[- ]driven|team player|detail[- ]oriented|hard[- ]?working|"
    r"synergy|dynamic|self[- ]starter|go[- ]getter|motivated|think outside the box|"
    r"wear many hats|proven track record|thought leader)\b",
    re.I,
)
MAX_BURNS = 7
MAX_SUMMARY_CHARS = 420
MAX_SKILL_ITEMS = 24


def _pick(options: tuple[str, ...], seed: str) -> str:
    return options[sum(ord(ch) for ch in seed) % len(options)]


def _seed(doc: dict[str, Any], jd: str) -> str:
    parts: list[str] = [jd, doc["contact"].get("name", ""), doc.get("summary", "")]
    for section in ("experience", "projects"):
        for entry in doc.get(section, []):
            parts.append(str(entry.get("role") or entry.get("name") or ""))
            parts.extend(str(b) for b in entry.get("bullets", []))
    for entry in doc.get("skills", []):
        parts.extend(str(item) for item in entry.get("items", []))
    return "|".join(parts)


def _quote(text: str, limit: int = 64) -> str:
    snippet = " ".join(text.split())
    if len(snippet) > limit:
        snippet = snippet[: limit - 3].rstrip() + "..."
    return snippet


def _bullets(doc: dict[str, Any], section: str) -> list[str]:
    out: list[str] = []
    for entry in doc.get(section, []):
        for bullet in entry.get("bullets", []):
            if str(bullet).strip():
                out.append(str(bullet).strip())
    return out


def _candidates(doc: dict[str, Any], jd: str, review: dict[str, Any]) -> list[dict[str, str]]:
    seed = _seed(doc, jd)
    contact = doc["contact"]
    burns: list[dict[str, str]] = []

    def add(rule: str, roasts: tuple[str, ...], fix: str) -> None:
        burns.append({
            "rule": rule,
            "roast": _pick(roasts, f"{seed}:{rule}"),
            "fix": fix,
        })

    exp_bullets = _bullets(doc, "experience")
    project_bullets = _bullets(doc, "projects")
    all_bullets = exp_bullets + project_bullets
    skill_items = [item for entry in doc["skills"] for item in entry.get("items", []) if str(item).strip()]
    has_experience = bool(doc["experience"])
    has_any_content = bool(
        str(doc["summary"]).strip()
        or has_experience
        or doc["education"]
        or doc["projects"]
        or doc["skills"]
        or any(str(v).strip() for v in contact.values())
    )

    if not has_any_content:
        add(
            "empty_resume",
            (
                "This resume is so empty it doubles as a mindfulness exercise.",
                "I have seen longer grocery lists. At least those had items.",
                "This is not a resume, it is a blank page with ambition.",
            ),
            "Start with your name, email, a one-line target title, and one experience or project with two bullets.",
        )

    if has_any_content and not str(contact.get("name", "")).strip():
        add(
            "missing_name",
            (
                "No name at the top. Recruiters love a mystery, just not this one.",
                "Anonymous resume: bold strategy, terrible callback rate.",
            ),
            "Put your full name and target title at the top of the page.",
        )

    if not str(contact.get("email", "")).strip():
        add(
            "missing_email",
            (
                "No email address. Carrier pigeon is not ATS-friendly.",
                "Your contact section has no email, which makes the 'contact' part optional.",
            ),
            "Add a professional email address at the top of the resume.",
        )

    if not str(contact.get("phone", "")).strip() and not str(contact.get("email", "")).strip():
        add(
            "missing_contact",
            (
                "No phone, no email. You are less reachable than a celebrity's agent.",
            ),
            "Add an email and a phone number so a recruiter can reach you.",
        )
    elif not str(contact.get("phone", "")).strip():
        add(
            "missing_phone",
            (
                "No phone number. Hopefully your inbox is faster than your ringtone.",
            ),
            "Add a phone number, or make sure your email is impossible to miss.",
        )

    if not str(doc["summary"]).strip():
        add(
            "missing_summary",
            (
                "No summary. Readers are thrown straight into the bullet points with zero warm-up.",
                "No summary means the hiring manager has to reverse-engineer your whole career from scratch.",
            ),
            "Add a 2-3 line summary: target role, years of experience, and one concrete strength.",
        )
    else:
        buzzwords = sorted({match.group(0).lower() for match in BUZZWORDS.finditer(doc["summary"])})
        if buzzwords:
            listed = ", ".join(buzzwords[:3])
            add(
                "buzzword_summary",
                (
                    f"Your summary says '{listed}'. That is a horoscope, not a qualification.",
                    f"'{buzzwords[0].title()}' is doing a lot of heavy lifting in that summary.",
                ),
                "Replace buzzwords with one concrete achievement and a number.",
            )
        if len(doc["summary"]) > MAX_SUMMARY_CHARS:
            add(
                "long_summary",
                (
                    "Your summary is longer than some of the jobs on your resume.",
                ),
                f"Trim the summary to about 2-3 lines (under {MAX_SUMMARY_CHARS} characters).",
            )

    if not has_experience and doc["projects"]:
        add(
            "no_experience",
            (
                "No work experience, only projects. Bold of you to let side quests carry the whole resume.",
            ),
            "Add any internship, freelance, or volunteer role, and keep projects as supporting proof.",
        )
    elif not has_experience:
        add(
            "no_experience",
            (
                "Experience section: [blank]. Even the heading is embarrassed.",
                "Your work history is classified information. Recruiters cannot hire what they cannot see.",
            ),
            "Add a role, internship, freelance project, or volunteer work with two measurable bullets.",
        )
    elif not exp_bullets:
        add(
            "no_bullets",
            (
                "You listed job titles with no bullets. Schrodinger's employee: hired and unproven at the same time.",
                "A list of job titles is a LinkedIn history, not a resume.",
            ),
            "Add two to four accomplishment bullets under each role.",
        )

    weak_bullets = [b for b in exp_bullets if WEAK_BULLET.match(b)]
    if weak_bullets:
        snippet = _quote(weak_bullets[0])
        add(
            "weak_bullet_start",
            (
                f"'{snippet}' opens like a job posting, not an achievement.",
                f"'{snippet}' is how you describe a chore, not a career win.",
                f"'{snippet}' starts with a yawn. Lead with what you actually did.",
            ),
            "Swap weak openers for action verbs (Built, Led, Reduced, Automated) and state the outcome.",
        )

    unquantified = [issue for issue in review["issues"] if issue["rule"] == "unquantified_bullet"]
    if unquantified:
        count = len(unquantified)
        if all_bullets and count >= len(all_bullets):
            add(
                "unquantified_bullet",
                (
                    f"None of your {len(all_bullets)} bullets contain a single number. 'Did stuff' is not a metric.",
                    f"{count} out of {len(all_bullets)} bullets are allergic to numbers. Impact without data is just a rumour.",
                ),
                "Add scale, %, $, or time saved to each bullet so the impact is measurable.",
            )
        else:
            add(
                "unquantified_bullet",
                (
                    f"{count} of your {len(all_bullets)} bullets have no numbers. Quantity is not your strong suit here.",
                ),
                "Add scale, %, $, or time saved to at least the most important bullets.",
            )

    if len(exp_bullets) == 1:
        add(
            "thin_bullets",
            (
                "One experience bullet. That is a teaser trailer, not a resume.",
            ),
            "Add at least two accomplishment bullets per role.",
        )

    keyword_match = review.get("keywordMatch")
    if keyword_match and keyword_match["missing"] and keyword_match["score"] < 60:
        missing = keyword_match["missing"]
        terms = ", ".join(missing[:4])
        add(
            "keyword_gap",
            (
                f"The job description asked for {terms}. You brought vibes.",
                f"Missing keywords include {terms}. The ATS is not fluent in vibes.",
                f"{terms} are in the job description and not in your resume. Bold omission.",
            ),
            f"Work these into real bullets or skills: {', '.join(missing[:6])}.",
        )

    if not doc["education"]:
        add(
            "no_education",
            (
                "Education section: missing in action. Did the diploma wander off?",
                "No education listed. Either you skipped school or skipped this section; both look suspicious.",
            ),
            "Add your degree, bootcamp, or relevant coursework (or a certifications section).",
        )

    if not skill_items:
        add(
            "no_skills",
            (
                "Skills section: empty. The ATS just swiped left.",
                "Zero skills listed. Confident, but not helpful to the keyword scanner.",
            ),
            "List 8-15 tools, languages, and methods you actually use, grouped by category.",
        )
    elif len(skill_items) < 3:
        add(
            "thin_skills",
            (
                f"Only {len(skill_items)} skill listed. That is a starter pack, not a toolkit.",
            ),
            "Add the rest of the tools, languages, and methods you use regularly.",
        )
    elif len(skill_items) > MAX_SKILL_ITEMS:
        add(
            "skill_dump",
            (
                f"{len(skill_items)} skills listed. Your resume is becoming a keyword dump.",
            ),
            f"Trim the skills list to the {MAX_SKILL_ITEMS} most relevant items for the role.",
        )

    if has_experience and not any(entry.get("start") or entry.get("end") or entry.get("current") for entry in doc["experience"]):
        add(
            "experience_missing_dates",
            (
                "No dates on your experience. Time is optional, apparently.",
            ),
            "Add start and end years (or mark the role current) for every experience entry.",
        )

    header_gaps = []
    if not str(contact.get("title", "")).strip():
        header_gaps.append("a target title")
    if not str(contact.get("location", "")).strip():
        header_gaps.append("a location")
    if not any(str(contact.get(key, "")).strip() for key in ("linkedin", "github", "website")):
        header_gaps.append("one profile link")
    if has_any_content and header_gaps:
        add(
            "thin_header",
            (
                f"Your header is missing {', '.join(header_gaps)}. Recruiters have to fill in the blanks.",
                f"No {', '.join(header_gaps)} in the header. Are you local, remote, or hiding in a bunker?",
            ),
            "Add a short target title, your city or 'Remote', and one LinkedIn/GitHub/portfolio link.",
        )

    if not doc["projects"] and not doc["certifications"] and has_experience:
        add(
            "no_proof",
            (
                "No projects and no certifications. Recruiters are asked to take your word for it.",
            ),
            "Add one project or certification that backs up your strongest skill.",
        )

    if not burns:
        add(
            "clean_resume",
            (
                "Honestly? This resume is annoyingly solid. I tried to be mean and failed.",
                "No obvious flaws. Your biggest weakness is making the rest of us look bad.",
                "I came to roast and found a well-structured resume. Disappointing.",
            ),
            "Tailor it to one specific job description and stop making the rest of us look bad.",
        )
    return burns


def _label(heat: int) -> str:
    if heat >= 80:
        return "Burnt to a Crisp"
    if heat >= 55:
        return "Well Done"
    if heat >= 30:
        return "Medium Rare"
    if heat >= 10:
        return "Lightly Toasted"
    return "Practically Unroastable"


def _verdict(heat: int) -> str:
    if heat >= 80:
        return "This needs a rebuild, not a tweak. Start with the fixes below."
    if heat >= 55:
        return "There is a real resume hiding under there. Let's dig it out."
    if heat >= 30:
        return "Solid bones, questionable seasoning. Fix the burns below and you are in good shape."
    if heat >= 10:
        return "A few small edits from being genuinely strong. Roast over."
    return "I tried to be mean and failed. Tailor this to the job and send it."


def roast_document(document: Any, job_description: Any = None) -> dict[str, Any]:
    """Return a deterministic roast: heat, label, verdict, and burns with fixes."""
    doc = normalize_document(document)
    jd = normalize_job_description(job_description or "")
    review = review_document(doc, jd)
    heat = max(0, min(100, int(round(100 - review["score"]))))
    label = _label(heat)
    candidates = _candidates(doc, jd, review)
    burns = candidates[:MAX_BURNS]
    return {
        "heat": heat,
        "label": label,
        "title": f"Roast report: {label}",
        "verdict": _verdict(heat),
        "burns": burns,
        "score": review["score"],
    }
