# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are job seekers who already have resume text or a PDF/DOCX/TXT resume and want to turn it into an editable, exportable resume without creating an account. They work locally or on a trusted intranet and care that their resume text is not stored by a server.

## Product Purpose

The product parses resumes into structured fields, predicts a job domain, and lets the user import those fields into an editor. The editor supports manual refinement, deterministic keyword/linter review against an optional job description, browser print/PDF output, and DOCX export. Success is a clean, reviewable resume produced without accounts, databases, or third-party model calls.

## Positioning

A local-first parser-to-builder pipeline: the existing parser is the on-ramp, the browser is the only draft store, and the server performs bounded, explicit, in-memory transformations only when the user requests parse, review, taxonomy, or export.

## Operating Context

Users open a Flask web app on `http://127.0.0.1:5000` or a trusted intranet. They paste text or upload a file on `/`, then open `/builder`. Drafts live in browser localStorage; JSON backup and restore provide manual recovery. Review and DOCX export send the current document to the server for that request only. Print/PDF uses the browser print system.

## Capabilities and Constraints

- Preserve the existing parser routes, behavior, and original tests.
- No database, accounts, server-side resume persistence, or third-party APIs.
- No build step and no new runtime dependencies for the builder.
- Parser page constraints observed by tests: no em dash or "Made with AI" in `index.html`; no `gradient` or `999px` in `style.css`.
- Review is deterministic: taxonomy aliases, keyword match, heuristic rules, and a weighted score.
- Privacy copy must match the real data flow: local draft plus transient parse/review/export requests.
- Undecided: whether `/` gets an additional "Build from scratch" CTA; whether unused `pymupdf` is removed in later housekeeping.

## Brand Commitments

Existing product name: Resume Parser, with a Builder surface. Voice is plain and functional. User-pinned visual direction for the builder: "Modern clean (Recommended)" with "Spacious light workspace, clearer hierarchy, refined typography, subtle blue/teal accent, polished cards and paper preview."

## Evidence on Hand

Repository evidence: `README.md`, `app.py`, `src/resume_parser/`, `src/resume_builder/`, `templates/`, `static/`, and 29 passing tests at the time of this redesign. Existing screenshots or brand assets are absent.

## Product Principles

1. The parser stays stable; the builder extends it additively.
2. The user's draft belongs to the browser, not the server.
3. Review feedback must be deterministic, testable, and explainable.
4. Export fidelity is section/order/text parity; browser print is authoritative for PDF.
5. Every network request containing resume data must be explicit and transient.

## Accessibility & Inclusion

Builder controls must be labelled, keyboard usable, and compatible with an `aria-live` review panel. Focus must survive structural edits. No account or identity assumptions are made.
