# Resume Parser with Machine Learning

A resume parsing and job domain classification application built with Python, Flask, scikit-learn, NLTK, and spaCy.

## Features
- **PDF, DOCX, and TXT Extraction** (`src/resume_parser/extractor.py`): Extracts text from PDFs (`pypdf`), Word documents including tables (`python-docx`), and plain text files.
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
- **Resume Builder** (`GET /builder`): Browser-only editor with local draft storage, JSON backup/restore, import from the parser (file upload or one-click "Open in Builder" handoff from parser results, plus a "Build from scratch" link on `/`), deterministic review with job-description keyword matching, print/PDF output, and DOCX export.
  - `GET /api/taxonomy`: Shared skill taxonomy and aliases
  - `POST /api/review`: Score, keyword match, and linter issues for a document
  - `POST /api/export/docx`: DOCX bytes for the current document

## Local Development

```powershell
# Run the Flask app locally
.\.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:5000` in your browser. Use the **Builder** nav link for the editor.

The builder keeps drafts in browser localStorage. It sends the current document and optional job description to the server only when you request import, review, or DOCX export; no resume data is persisted server-side. Run the app only on localhost or a trusted intranet unless you add authentication and transport security.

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
