# Resume Builder with Machine Learning Ingestion

[![CI](https://github.com/Krypton-art/resume-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/Krypton-art/resume-builder/actions/workflows/ci.yml)

A local-first resume builder built with Python, Flask, scikit-learn, NLTK, and spaCy. Upload a PDF, DOCX, or TXT resume on `/` to turn it into an editable browser draft, then refine it with deterministic job-description matching and DOCX/PDF export. No accounts, no database, and no server-side resume storage: drafts live in your browser, and the server only transforms data transiently on request.

## Screenshots

Builder workspace with local draft storage and deterministic review:

![Resume Builder editor](docs/images/builder.jpg)

## Features
- **Unified Builder Workspace** (`GET /`): The landing screen is a clean upload card with a dropzone (PDF/DOCX/TXT, 10 MB), **Start from scratch**, and **Load sample**; the editor workspace stays hidden until you choose an action. Uploading parses the file into an editable draft; if the current draft already has content, the import becomes a new named draft so existing work is preserved. A persistent post-upload card offers **Edit resume** (opens the editor and focuses it) and **Roast my resume** (opens the workspace, runs the deterministic roast, and scrolls to the report); neither action dismisses the card. `GET /builder` redirects to `/`.
- **PDF, DOCX, and TXT Extraction** (`src/resume_parser/extractor.py`): Extracts text from PDFs with layout-aware ordering for two-column pages (PyMuPDF) and legacy extraction otherwise (`pypdf`), Word documents including tables (`python-docx`), and plain text files. Image-only (scanned) PDFs are detected and reported with a clear error instead of an empty parse.
- **NLP Pipeline** (`src/resume_parser/nlp_pipeline.py`):
  - **NLTK** preprocessing (URL and email stripping, tokenization, stopword filtering, WordNet lemmatization).
  - **spaCy** Named Entity Recognition (`PERSON`, `ORG`, `GPE`, `DATE`), `PhraseMatcher`, and pattern matching for contact details, categorized skills, education, and experience.
- **ML Domain Classifier** (`src/resume_parser/classifier.py`):
  - Combines TF-IDF n-grams (`1-2`) with `ResumeFeatureTransformer` (domain skill counts and normalized skill ratios) via `FeatureUnion`.
  - Compares `LogisticRegression`, calibrated `LinearSVC`, and `RandomForestClassifier` with 5-fold Stratified Cross-Validation on a 240-resume dataset (`data/resumes_dataset.csv`) across 6 job domains.
- **Flask Web UI and REST API** (`app.py`):
  - `GET /`: Resume Builder workspace
  - `GET /builder`: Redirects to `/`
  - `GET /privacy`: Privacy Policy page
  - `GET /terms`: Terms and Conditions page
  - `POST /api/parse`: Multipart file upload (`file`) only; PDF, DOCX, or TXT
  - `GET /api/metrics` and `GET /api/health`
- **Resume Builder Features**: Named local drafts, undo/redo, JSON backup/restore, deterministic review with job-description keyword/phrase matching and quantified-bullet checks, a **Roast my resume** button that turns findings into playful burns with concrete fixes, print/PDF output, and DOCX export.
  - `GET /api/taxonomy`: Shared skill taxonomy and aliases
  - `POST /api/review`: Score, keyword match, and linter issues for a document
  - `POST /api/roast`: Deterministic roast report (heat, label, burns with fixes) for a document and optional job description
  - `POST /api/export/docx`: DOCX bytes for the current document

## Hardening, Performance, and Accessibility

This is a local-first, single-user tool with no database, accounts, cookies, or third-party APIs, so the hardening work focuses on its real attack surface and runtime instead of a hosted SaaS stack.

- **Security headers and CSP** (`app.py`): every response sends `Content-Security-Policy` (`default-src 'self'`, no inline script/style), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `Cross-Origin-Opener-Policy`. HSTS is emitted only on HTTPS requests.
- **Cross-site request protection**: state-changing requests must not be cross-site. Requests with `Sec-Fetch-Site: cross-site` or a foreign `Origin`/`Referer` get `403 cross_origin_forbidden`. Because the app has no cookies or auth session, this same-origin check replaces CSRF tokens.
- **Server validation**: JSON bodies are capped and must be `application/json`; uploads are capped at 10 MB with magic-byte/zip-bomb checks; resume text, filenames, and job descriptions have explicit size limits; API 404/405/413/500 responses use JSON error envelopes, while pages get a small HTML error page.
- **Caching**: HTML and API responses are `no-store`; `/api/taxonomy` is cached for a day; versioned static assets (`?v=`) are immutable for a year, unversioned assets for an hour.
- **Client resilience**: `static/http.js` adds timeouts and retries network errors, `429`, and `5xx` responses with exponential backoff (never retrying `4xx` or aborted requests). Uploads validate file type and the 10 MB limit before sending; the builder dedupes identical review requests and aborts stale ones; exports disable while in flight; upload, review, and roast panels show retryable error states. A small browser `error`/`unhandledrejection` boundary shows a dismissible notice instead of failing silently.
- **Accessibility and design tokens**: shared color, spacing, radius, shadow, focus, and motion tokens live in `:root` in `static/style.css`; text token pairs are contrast-audited in `tests/js_contrast_check.mjs`; every page has a skip link, `:focus-visible` outlines, and `prefers-reduced-motion` support. The editor and preview preserve scroll position across re-renders.
- **HTTPS and graceful shutdown**: local development binds `127.0.0.1` over HTTP. For a TLS-terminating reverse proxy, set `TRUST_PROXY=1` and `APP_DOMAIN`; HSTS is added once requests arrive as HTTPS. `python app.py` uses a threaded WSGI server that shuts down on `SIGINT`/`SIGTERM`, with `HOST`/`PORT` overrides.
- **Load testing**: `python scripts/load_test.py --endpoint health --requests 50 --concurrency 5` (or `--endpoint review|taxonomy|parse`, `--url` for a live server) reports RPS and p50/p95 latency.

Items from generic SaaS checklists that do not apply: database read replicas/migrations/partitioning (no database), refresh-token rotation (no accounts/sessions), object storage/CDN uploads (files are processed transiently in memory), autoscaling (single local process), dead-letter queues (no background jobs), hosted uptime alerts, and React error boundaries (the frontend is vanilla JS with a browser-level error boundary).

## Local Development

```powershell
# Create a virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt

# Download the spaCy model used for named entity recognition
.\.venv\Scripts\python.exe -m spacy download en_core_web_sm

# NLTK corpora for lemmatization/stopwords (the app also attempts this download automatically on first use)
.\.venv\Scripts\python.exe -c "import nltk; nltk.download('stopwords'); nltk.download('wordnet'); nltk.download('punkt_tab')"

# Run the Flask app locally
.\.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:5000` in your browser. `/` is the Builder workspace; `/builder` redirects there. On first run the domain classifier trains itself from `data/resumes_dataset.csv` if no saved model exists.

The builder keeps drafts in browser localStorage. It sends the uploaded file, current document, and optional job description to the server only when you request upload parsing, review, roast, or DOCX export; no resume data is persisted server-side. Run the app only on localhost or a trusted intranet unless you add authentication and transport security.

## Limitations

- Extraction is heuristic (regex patterns + spaCy NER): unusual layouts, heavy table use, or icon-font glyphs can still produce imperfect fields. Always review imported fields before relying on them.
- Scanned/image-only PDFs are OCRed automatically when Tesseract is installed (`apt install tesseract-ocr` on Linux, or the Tesseract installer on Windows); without it they are rejected with a clear message. OCR covers at most the first 10 pages.
- The domain classifier is trained on a bundled 240-resume dataset across 6 domains; its prediction is returned with the parse response as internal ingestion metadata and is not shown as a ranking in the Builder.
- The builder keeps named drafts, undo/redo history, and template choice in browser localStorage. Use JSON download/load or "Backup all drafts" for portable backups; clearing site data removes local drafts.

## Pre-Launch Custom Domain Configuration

Before launching publicly:
1. Point your domain's DNS (`A` or `CNAME` record) to your hosting server or reverse proxy with TLS enabled.
2. Set `APP_DOMAIN` and `CONTACT_EMAIL` in the environment before starting the WSGI server (for example, `waitress` or `gunicorn`):

```powershell
$env:APP_DOMAIN = "yourdomain.com"
$env:CONTACT_EMAIL = "support@yourdomain.com"
```

## Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node tests/js_schema_check.mjs
node tests/js_skill_cap_check.mjs
node tests/js_handoff_check.mjs
node tests/js_importer_check.mjs
node tests/js_drafts_check.mjs
node tests/js_http_check.mjs
node tests/js_api_check.mjs
node tests/js_scroll_check.mjs
node tests/js_contrast_check.mjs
node tests/js_roast_check.mjs
node tests/js_upload_check.mjs
```
