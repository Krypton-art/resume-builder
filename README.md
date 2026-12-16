# Resume Parser with Machine Learning

[![CI](https://github.com/Krypton-art/resume-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/Krypton-art/resume-builder/actions/workflows/ci.yml)

A local-first resume parser and builder built with Python, Flask, scikit-learn, NLTK, and spaCy. Upload a PDF, DOCX, or TXT resume to extract structured fields and classify its job domain, then refine it in a browser builder with deterministic job-description matching and DOCX/PDF export. No accounts, no database, and no server-side resume storage: drafts live in your browser, and the server only transforms data transiently on request.

## Screenshots

Parser results with one-click handoff to the Builder:

![Resume Parser results](docs/images/parser.jpg)

Builder editor with local draft storage and deterministic review:

![Resume Builder editor](docs/images/builder.jpg)

## Features
- **PDF, DOCX, and TXT Extraction** (`src/resume_parser/extractor.py`): Extracts text from PDFs with layout-aware ordering for two-column pages (PyMuPDF) and legacy extraction otherwise (`pypdf`), Word documents including tables (`python-docx`), and plain text files. Image-only (scanned) PDFs are detected and reported with a clear error instead of an empty parse.
- **NLP Pipeline** (`src/resume_parser/nlp_pipeline.py`):
  - **NLTK** preprocessing (URL and email stripping, tokenization, stopword filtering, WordNet lemmatization).
  - **spaCy** Named Entity Recognition (`PERSON`, `ORG`, `GPE`, `DATE`), `PhraseMatcher`, and pattern matching for contact details, categorized skills, education, and experience.
- **ML Domain Classifier** (`src/resume_parser/classifier.py`):
  - Combines TF-IDF n-grams (`1-2`) with `ResumeFeatureTransformer` (domain skill counts and normalized skill ratios) via `FeatureUnion`.
  - Compares `LogisticRegression`, calibrated `LinearSVC`, and `RandomForestClassifier` with 5-fold Stratified Cross-Validation on a 240-resume dataset (`data/resumes_dataset.csv`) across 6 job domains.
- **Flask Web UI and REST API** (`app.py`):
  - `GET /`: Resume upload and text parsing interface
  - `GET /privacy`: Privacy Policy page
  - `GET /terms`: Terms and Conditions page
  - `POST /api/parse`: Multipart file (`file`) or JSON (`{"text": "..."}`) endpoint
  - `GET /api/metrics` and `GET /api/health`
- **Resume Builder** (`GET /builder`): Browser-only editor with local draft storage, JSON backup/restore, import from the parser (file upload or one-click "Open in Builder" handoff from parser results, plus a "Build from scratch" link on `/`), deterministic review with job-description keyword/phrase matching and quantified-bullet checks, print/PDF output, and DOCX export.
  - `GET /api/taxonomy`: Shared skill taxonomy and aliases
  - `POST /api/review`: Score, keyword match, and linter issues for a document
  - `POST /api/export/docx`: DOCX bytes for the current document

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

Open `http://127.0.0.1:5000` in your browser. Use the **Builder** nav link for the editor. On first run the domain classifier trains itself from `data/resumes_dataset.csv` if no saved model exists.

The builder keeps drafts in browser localStorage. It sends the current document and optional job description to the server only when you request import, review, or DOCX export; no resume data is persisted server-side. Run the app only on localhost or a trusted intranet unless you add authentication and transport security.

## Limitations

- Extraction is heuristic (regex patterns + spaCy NER): unusual layouts, heavy table use, or icon-font glyphs can still produce imperfect fields. Always review parsed output before relying on it.
- Scanned/image-only PDFs are OCRed automatically when Tesseract is installed (`apt install tesseract-ocr` on Linux, or the Tesseract installer on Windows); without it they are rejected with a clear message. OCR covers at most the first 10 pages.
- The domain classifier is trained on a bundled 240-resume dataset across 6 domains; treat its predictions as indicative, not authoritative.
- The builder stores a single draft in browser localStorage. Use JSON download/load for backups or multiple versions.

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
.\.venv\Scripts\pytest.exe -v
```
