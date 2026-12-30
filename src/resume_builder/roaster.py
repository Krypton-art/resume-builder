"""Deterministic resume roaster: turns real review findings into brutal burns.

No LLM, no randomness, no network: a roast is a pure function of the document
and optional job description, and every burn pairs a savage joke with a
concrete fix.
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
                "This isn't a resume; it's a blank page with delusions of grandeur.",
                "I've seen longer text messages. At least those had a point.",
                "Calling this a resume is generous. It's an empty threat with formatting.",
            ),
            "Start with your name, email, a one-line target title, and one experience or project with two bullets.",
        )

    if has_any_content and not str(contact.get("name", "")).strip():
        add(
            "missing_name",
            (
                "No name at the top. Recruiters love a mystery, but this is just witness protection.",
                "Anonymous resume: bold strategy for someone who actually wants to get hired.",
            ),
            "Put your full name and target title at the top of the page.",
        )

    if not str(contact.get("email", "")).strip():
        add(
            "missing_email",
            (
                "No email address. Carrier pigeon has better ATS integration.",
                "Your contact section has no email. Even a carrier pigeon would've included a way to reply.",
            ),
            "Add a professional email address at the top of the resume.",
        )

    if not str(contact.get("phone", "")).strip() and not str(contact.get("email", "")).strip():
        add(
            "missing_contact",
            (
                "No phone, no email. You're less reachable than a celebrity's burner phone.",
            ),
            "Add an email and a phone number so a recruiter can reach you.",
        )
    elif not str(contact.get("phone", "")).strip():
        add(
            "missing_phone",
            (
                "No phone number. Good luck being reached by anything slower than telepathy.",
            ),
            "Add a phone number, or make sure your email is impossible to miss.",
        )

    if not str(doc["summary"]).strip():
        add(
            "missing_summary",
            (
                "No summary. You just dump recruiters into your career history like a bad tour guide.",
                "No summary means the hiring manager has to play archaeologist to figure out what you even do.",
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
                    f"Your summary says '{listed}'. That's not a qualification, that's a fortune cookie with a LinkedIn account.",
                    f"'{buzzwords[0].title()}' is doing all the heavy lifting here, and it still has no idea what your job is.",
                ),
                "Replace buzzwords with one concrete achievement and a number.",
            )
        if len(doc["summary"]) > MAX_SUMMARY_CHARS:
            add(
                "long_summary",
                (
                    "Your summary is longer than some of the jobs on your resume. Nobody asked for the memoir.",
                ),
                f"Trim the summary to about 2-3 lines (under {MAX_SUMMARY_CHARS} characters).",
            )

    if not has_experience and doc["projects"]:
        add(
            "no_experience",
            (
                "No work experience, just projects. Bold move letting side quests carry your entire career.",
            ),
            "Add any internship, freelance, or volunteer role, and keep projects as supporting proof.",
        )
    elif not has_experience:
        add(
            "no_experience",
            (
                "Experience section: [blank]. Even the heading is embarrassed to be here.",
                "Your work history is classified information. Recruiters can't hire what they can't see.",
            ),
            "Add a role, internship, freelance project, or volunteer work with two measurable bullets.",
        )
    elif not exp_bullets:
        add(
            "no_bullets",
            (
                "Job titles with no bullets. Schrodinger's employee: hired and completely unproven at the same time.",
                "A list of job titles isn't a resume, it's a LinkedIn history with better formatting.",
            ),
            "Add two to four accomplishment bullets under each role.",
        )

    weak_bullets = [b for b in exp_bullets if WEAK_BULLET.match(b)]
    if weak_bullets:
        snippet = _quote(weak_bullets[0])
        add(
            "weak_bullet_start",
            (
                f"'{snippet}' is the verbal equivalent of a shrug. A job posting has more action than this.",
                f"'{snippet}' reads like a chore wheel, not an accomplishment.",
                f"'{snippet}' starts with a yawn. What did you actually do, or did you just exist near the work?",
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
                    f"Not one of your {len(all_bullets)} bullets has a number. 'Did stuff' is not a metric, it's a confession.",
                    f"{count} of {len(all_bullets)} bullets are allergic to numbers. No data, no impact, just vibes and a prayer.",
                    f"{count} of {len(all_bullets)} bullets have zero numbers. Impressive how much nothing you managed to describe.",
                ),
                "Add scale, %, $, or time saved to each bullet so the impact is measurable.",
            )
        else:
            add(
                "unquantified_bullet",
                (
                    f"{count} of your {len(all_bullets)} bullets have no numbers. 'Made an impact' is a feeling, not evidence.",
                ),
                "Add scale, %, $, or time saved to at least the most important bullets.",
            )

    if len(exp_bullets) == 1:
        add(
            "thin_bullets",
            (
                "One experience bullet. That's not a resume, that's a teaser for a job you probably didn't do.",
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
                f"The job description asks for {terms}. You brought vibes and a prayer. Bold.",
                f"Missing keywords include {terms}. The ATS does not speak 'vibes', and neither does the hiring manager.",
                f"{terms} are in the job description and somehow absent from your resume. Did you read it, or just apply blindly?",
            ),
            f"Work these into real bullets or skills: {', '.join(missing[:6])}.",
        )

    if not doc["education"]:
        add(
            "no_education",
            (
                "Education section: missing in action. Did the diploma wander off, or did you just hope nobody would ask?",
                "No education listed. Either you skipped school or skipped this section; both look suspicious.",
            ),
            "Add your degree, bootcamp, or relevant coursework (or a certifications section).",
        )

    if not skill_items:
        add(
            "no_skills",
            (
                "Skills section: empty. The ATS just swiped left so hard it cracked the screen.",
                "Zero skills listed. Confident, but completely useless to every keyword scanner on the planet.",
            ),
            "List 8-15 tools, languages, and methods you actually use, grouped by category.",
        )
    elif len(skill_items) < 3:
        add(
            "thin_skills",
            (
                f"Only {len(skill_items)} skill listed. That's not a toolkit, it's a participation trophy.",
            ),
            "Add the rest of the tools, languages, and methods you use regularly.",
        )
    elif len(skill_items) > MAX_SKILL_ITEMS:
        add(
            "skill_dump",
            (
                f"{len(skill_items)} skills listed. This isn't a resume, it's a keyword dump with a pulse.",
            ),
            f"Trim the skills list to the {MAX_SKILL_ITEMS} most relevant items for the role.",
        )

    if has_experience and not any(entry.get("start") or entry.get("end") or entry.get("current") for entry in doc["experience"]):
        add(
            "experience_missing_dates",
            (
                "No dates on your experience. Time is apparently optional, just like accountability.",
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
                f"Your header is missing {', '.join(header_gaps)}. Recruiters are left playing mad libs with your career.",
                f"No {', '.join(header_gaps)} in the header. Are you local, remote, or just hiding from recruiters?",
            ),
            "Add a short target title, your city or 'Remote', and one LinkedIn/GitHub/portfolio link.",
        )

    if not doc["projects"] and not doc["certifications"] and has_experience:
        add(
            "no_proof",
            (
                "No projects and no certifications. Recruiters are supposed to just take your word for it? Cute.",
            ),
            "Add one project or certification that backs up your strongest skill.",
        )

    if not burns:
        add(
            "clean_resume",
            (
                "Annoyingly solid. I tried to find something to tear apart and honestly, you made it difficult.",
                "No obvious flaws. Your biggest weakness is making everyone else's resume look like a rough draft.",
                "I came here to roast you and found a well-structured resume. Deeply disappointing.",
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
        return "Half-Baked"
    if heat >= 10:
        return "Lightly Toasted"
    return "Practically Unroastable"


def _verdict(heat: int) -> str:
    if heat >= 80:
        return "This is not a resume, it's a cry for help formatted in bullet points. Rebuild it from the fixes below."
    if heat >= 55:
        return "There is a real resume buried under this mess. Bring a shovel and work through the fixes below."
    if heat >= 30:
        return "Passable bones, embarrassing execution. Fix the burns below before a recruiter actually reads this."
    if heat >= 10:
        return "A few weak spots stand between you and a callback. Patch them before someone notices."
    return "I came to roast and found almost nothing to insult. Annoying. Tailor it to the job and send it."


def roast_document(document: Any, job_description: Any = None) -> dict[str, Any]:
    """Return a deterministic brutal roast: heat, label, verdict, and burns with fixes."""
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
        "title": f"Brutal roast: {label}",
        "verdict": _verdict(heat),
        "burns": burns,
        "score": review["score"],
    }
