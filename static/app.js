import { fetchWithRetry } from './http.js'

const SAMPLES = {
  ds: `Ananya Sharma
Senior Data Scientist | Bengaluru, India
Email: ananya.sharma@example.com | Phone: +1-555-312-8842
LinkedIn: linkedin.com/in/ananya-sharma-21 | GitHub: github.com/ananyasharma

SUMMARY
Machine Learning and NLP engineer with 5+ years building predictive models and text extraction pipelines using Python, scikit-learn, NLTK, and spaCy.

SKILLS
Python, scikit-learn, NLTK, spaCy, Pandas, NumPy, PyTorch, SQL, Flask, Docker, Feature Engineering, Cross-Validation, NLP

EXPERIENCE
Data Scientist | NovaFin Analytics (2022 - Present)
- Trained multi-class resume and document classifiers using scikit-learn with 5-fold cross-validation.
- Built spaCy NER and NLTK preprocessing pipelines deployed via Flask microservices.

ML Engineer | Helios AI (2020 - 2022)
- Engineered TF-IDF and behavioral features across 250k customer records.

EDUCATION
M.S. in Data Science, Indian Institute of Technology Delhi (2020) | GPA: 3.88/4.0`,

  swe: `Ethan Miller
Backend Software Engineer | Seattle, WA
Email: ethan.miller@example.com | Phone: +1-555-741-2209
LinkedIn: linkedin.com/in/ethan-miller-9 | GitHub: github.com/ethanmiller

SUMMARY
Software Engineer with 4+ years building distributed REST APIs and microservices in Python, Go, and TypeScript.

SKILLS
Python, Go, TypeScript, Flask, FastAPI, PostgreSQL, Redis, Docker, Kubernetes, Git, Unit Testing, CI/CD, Microservices

EXPERIENCE
Software Engineer | Apex Cloud Systems (2022 - Present)
- Architected low-latency PostgreSQL and Redis-backed microservices handling 40k rpm.
- Automated unit and integration test pipelines in GitHub Actions.

EDUCATION
B.S. in Computer Science, University of Washington (2021) | GPA: 3.74/4.0`,

  sec: `Neha Kapoor
Application Security Engineer | Austin, TX
Email: neha.kapoor@example.com | Phone: +1-555-609-4410
LinkedIn: linkedin.com/in/neha-kapoor-5

SUMMARY
Cybersecurity practitioner specializing in OWASP Top 10 threat modeling, SAST/DAST automation, and cloud IAM hardening.

SKILLS
OWASP Top 10, Burp Suite, SIEM, Splunk, Penetration Testing, Incident Response, Threat Modeling, IAM, Zero Trust, Python, Linux, AWS

EXPERIENCE
Security Engineer | Cobalt Networks (2021 - Present)
- Automated SAST and DAST security gates across CI pipelines and led SOC 2 compliance readiness.
- Investigated Splunk SIEM alerts and performed web application penetration testing.

EDUCATION
M.S. in Information Security, Georgia Institute of Technology (2021) | GPA: 3.81/4.0`,
};

const HANDOFF_KEY = "resume-builder:handoff-v1";
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];

const form = document.getElementById("parseForm");
const fileInput = document.getElementById("fileInput");
const dropzone = document.getElementById("dropzone");
const fileLabel = document.getElementById("fileLabel");
const resumeText = document.getElementById("resumeText");
const submitBtn = document.getElementById("submitBtn");
const errorBox = document.getElementById("errorBox");
const errorMsg = document.getElementById("errorMsg");
const retryBtn = document.getElementById("retryBtn");
const emptyState = document.getElementById("emptyState");
const resultsContent = document.getElementById("resultsContent");
const openInBuilder = document.getElementById("openInBuilder");

let lastPayload = null;
let submitting = false;

function errorMessage(payload, fallback) {
  if (!payload) return fallback;
  if (typeof payload.error === "string") return payload.error;
  if (payload.error && typeof payload.error.message === "string") return payload.error.message;
  return fallback;
}

function showError(message, { retryable = false } = {}) {
  if (!errorBox || !errorMsg) return;
  errorMsg.textContent = message;
  errorBox.hidden = false;
  if (retryBtn) retryBtn.hidden = !retryable;
}

function clearError() {
  if (errorBox) errorBox.hidden = true;
  if (errorMsg) errorMsg.textContent = "";
  if (retryBtn) retryBtn.hidden = true;
}

openInBuilder.addEventListener("click", () => {
  if (!lastPayload) return;
  try {
    sessionStorage.setItem(HANDOFF_KEY, JSON.stringify(lastPayload));
  } catch {
    showError("Could not hand off to the Builder in this browser. Use Import parsed resume there instead.");
    return;
  }
  window.location.href = "/builder";
});

function describeFile(file) {
  if (!file) return "";
  return `Selected: ${file.name}`;
}

function validateInput() {
  if (fileInput.files.length > 0) {
    const file = fileInput.files[0];
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
      return { ok: false, message: "Unsupported file type. Choose a PDF, DOCX, or TXT file." };
    }
    if (file.size === 0) {
      return { ok: false, message: "That file is empty. Choose another file or paste resume text." };
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      return { ok: false, message: "That file is larger than 10 MB. Choose a smaller file." };
    }
    return { ok: true };
  }
  if (!resumeText.value.trim()) {
    return { ok: false, message: "Provide a PDF/DOCX/TXT file or non-empty resume text." };
  }
  return { ok: true };
}

fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    fileLabel.textContent = describeFile(fileInput.files[0]);
    const check = validateInput();
    if (!check.ok) showError(check.message);
    else clearError();
  } else {
    fileLabel.textContent = "Select a PDF, DOCX, or TXT file, or drop it here";
    clearError();
  }
});

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));

dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files.length > 0) {
    fileInput.files = e.dataTransfer.files;
    fileLabel.textContent = describeFile(e.dataTransfer.files[0]);
    const check = validateInput();
    if (!check.ok) showError(check.message);
    else clearError();
  }
});

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", () => {
    fileInput.value = "";
    fileLabel.textContent = "Select a PDF, DOCX, or TXT file, or drop it here";
    resumeText.value = SAMPLES[btn.dataset.sample] || "";
    clearError();
    lastPayload = null;
    openInBuilder.hidden = true;
  });
});

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function renderProbBars(probabilities) {
  const container = document.getElementById("probBars");
  container.replaceChildren();
  for (const p of probabilities || []) {
    const pct = (p.confidence * 100).toFixed(1);
    const row = document.createElement("div");
    row.className = "prob-row";
    const label = document.createElement("span");
    label.textContent = p.domain;
    const track = document.createElement("div");
    track.className = "bar-track";
    const fill = document.createElement("div");
    fill.className = "bar-fill";
    fill.style.width = `${pct}%`;
    track.append(fill);
    const value = document.createElement("span");
    value.textContent = `${pct}%`;
    row.append(label, track, value);
    container.append(row);
  }
}

function renderResults(data) {
  const { classification, parsed } = data;
  emptyState.hidden = true;
  resultsContent.hidden = false;

  document.getElementById("predictedDomain").textContent = classification.predicted_domain;
  document.getElementById("predictedConfidence").textContent = `${(classification.confidence * 100).toFixed(1)}%`;

  renderProbBars(classification.probabilities);

  const contactEntries = Object.entries(parsed.contact || {}).filter(([, v]) => Boolean(v));
  document.getElementById("contactGrid").innerHTML = contactEntries.length
    ? contactEntries
        .map(([k, v]) => `<div class="contact-item"><span>${escapeHtml(k)}</span>${escapeHtml(v)}</div>`)
        .join("")
    : `<div class="contact-item">No contact fields detected.</div>`;

  document.getElementById("skillCount").textContent = parsed.skills?.count ?? 0;
  const skillCats = Object.entries(parsed.skills?.by_category || {});
  document.getElementById("skillsContainer").innerHTML = skillCats.length
    ? skillCats
        .map(
          ([cat, items]) => `
            <div>
              <div class="skill-cat-title">${escapeHtml(cat)}</div>
              <div class="tags">${items.map((s) => `<span class="tag">${escapeHtml(s)}</span>`).join("")}</div>
            </div>`
        )
        .join("")
    : `<span class="drop-hint">No taxonomy skills matched.</span>`;

  document.getElementById("expYears").textContent = parsed.experience?.estimated_years ?? 0;
  const expEntries = parsed.experience?.entries || [];
  document.getElementById("experienceList").innerHTML = expEntries.length
    ? expEntries
        .map(
          (e) => `
            <div class="entry">
              <strong>${escapeHtml(e.role || "Role")}</strong>${e.company ? ` | ${escapeHtml(e.company)}` : ""}
              ${e.dates ? `<div class="entry-meta">${escapeHtml(e.dates)}</div>` : ""}
              ${e.bullets?.length ? `<ul>${e.bullets.map((b) => `<li>${escapeHtml(b)}</li>`).join("")}</ul>` : ""}
            </div>`
        )
        .join("")
    : `<div class="entry">No structured experience entries detected.</div>`;

  const eduEntries = parsed.education || [];
  document.getElementById("educationList").innerHTML = eduEntries.length
    ? eduEntries
        .map(
          (e) => `
            <div class="entry">
              <strong>${escapeHtml(e.degree || e.raw)}</strong>
              <div class="entry-meta">${escapeHtml([e.institution, e.year, e.gpa ? `GPA ${e.gpa}` : ""].filter(Boolean).join(" | "))}</div>
            </div>`
        )
        .join("")
    : `<div class="entry">No education entries detected.</div>`;

  const nerEntries = Object.entries(parsed.entities || {});
  document.getElementById("nerContainer").innerHTML = nerEntries
    .map(
      ([label, vals]) => `
        <div class="ner-box">
          <strong>${escapeHtml(label)}</strong>
          <div>${vals.length ? vals.map(escapeHtml).join(", ") : "None"}</div>
        </div>`
    )
    .join("");
}

function setLoading(isLoading) {
  submitBtn.disabled = isLoading;
  submitBtn.textContent = isLoading ? "Parsing..." : "Parse Resume";
  form.setAttribute("aria-busy", isLoading ? "true" : "false");
}

async function submitForm() {
  if (submitting) return;
  const check = validateInput();
  if (!check.ok) {
    showError(check.message);
    return;
  }
  clearError();
  lastPayload = null;
  openInBuilder.hidden = true;
  submitting = true;
  setLoading(true);

  try {
    let response;
    if (fileInput.files.length > 0) {
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      response = await fetchWithRetry("/api/parse", { method: "POST", body: fd }, { retries: 1 });
    } else {
      response = await fetchWithRetry("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: resumeText.value }),
      }, { retries: 1 });
    }
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(errorMessage(payload, "Parsing failed."));
    }
    renderResults(payload);
    lastPayload = payload;
    openInBuilder.hidden = false;
  } catch (err) {
    const retryable = err?.retryable !== false && !/provide a|unsupported|too large|empty/i.test(err?.message || "");
    showError(err?.message || "Parsing failed.", { retryable });
  } finally {
    submitting = false;
    setLoading(false);
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  submitForm();
});

if (retryBtn) {
  retryBtn.addEventListener("click", () => {
    clearError();
    submitForm();
  });
}

resumeText.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    form.requestSubmit();
  }
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && errorBox && !errorBox.hidden) clearError();
});
