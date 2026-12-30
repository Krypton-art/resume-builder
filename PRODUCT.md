# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are job seekers who already have resume text or a PDF/DOCX/TXT resume and want to turn it into an editable, exportable resume without creating an account. They work locally or on a trusted intranet and care that their resume text is not stored by a server.

## Product Purpose

The product is a single-page resume builder. Users upload a PDF/DOCX/TXT resume on `/`, have it converted into an editable draft, refine it manually, check it against an optional job description, roast it for playful deterministic feedback, and export it via browser print/PDF or DOCX. Success is a clean, reviewable resume produced without accounts, databases, or third-party model calls.

## Positioning

A local-first browser builder with in-memory upload ingestion: the browser is the only draft store, and the server performs bounded, explicit, in-memory transformations only when the user requests parse, review, roast, taxonomy, or export.

## Operating Context

Users open a Flask web app on `http://127.0.0.1:5000` or a trusted intranet. `/` is the Builder workspace (empty state shows upload dropzone, Start from scratch, and Load sample); `/builder` redirects to `/`. Drafts live in browser localStorage; JSON backup and restore provide manual recovery. Review, roast, and DOCX export send the current document to the server for that request only. Print/PDF uses the browser print system.

## Capabilities and Constraints

- Unified Builder workspace at `/` with upload-first onboarding; parser page and paste-text workflow are removed.
- Uploading over a draft with content creates a new named draft and preserves the existing one.
- No database, accounts, server-side resume persistence, or third-party APIs.
- No build step and no new runtime dependencies for the builder.
- Page constraints observed by tests: no em dash or "Made with AI" in `/` HTML; no `gradient` or `999px` in `style.css`; no inline styles or scripts for CSP.
- Review is deterministic: taxonomy aliases, keyword match, heuristic rules, and a weighted score. Roast is deterministic over the same findings.
- Privacy copy must match the real data flow: local drafts plus transient upload/review/roast/export requests.
- Upload validation: PDF/DOCX/TXT only, 10 MB maximum; API accepts multipart file uploads only.

## Brand Commitments

Existing product name: Resume Builder. Voice is plain and functional. User-pinned visual direction for the builder: "Modern clean (Recommended)" with "Spacious light workspace, clearer hierarchy, refined typography, subtle blue/teal accent, polished cards and paper preview."

## Evidence on Hand

Repository evidence: `README.md`, `app.py`, `src/resume_parser/`, `src/resume_builder/`, `templates/`, `static/`, and the test suite (`tests/`).

## Product Principles

1. Upload is the on-ramp; the builder is the single workspace.
2. The user's draft belongs to the browser, not the server.
3. Review and roast feedback must be deterministic, testable, and explainable.
4. Export fidelity is section/order/text parity; browser print is authoritative for PDF.
5. Every network request containing resume data must be explicit and transient.

## Accessibility & Inclusion

Builder controls must be labelled, keyboard usable, and compatible with an `aria-live` review panel. Focus must survive structural edits. No account or identity assumptions are made.
