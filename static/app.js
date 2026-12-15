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

const form = document.getElementById("parseForm");
const fileInput = document.getElementById("fileInput");
const dropzone = document.getElementById("dropzone");
const fileLabel = document.getElementById("fileLabel");
const resumeText = document.getElementById("resumeText");
const submitBtn = document.getElementById("submitBtn");
const errorMsg = document.getElementById("errorMsg");
const emptyState = document.getElementById("emptyState");
const resultsContent = document.getElementById("resultsContent");
const openInBuilder = document.getElementById("openInBuilder");

let lastPayload = null;

openInBuilder.addEventListener("click", () => {
  if (!lastPayload) return;
  try {
    sessionStorage.setItem(HANDOFF_KEY, JSON.stringify(lastPayload));
  } catch {
    errorMsg.textContent = "Could not hand off to the Builder in this browser. Use Import parsed resume there instead.";
    errorMsg.hidden = false;
    return;
  }
  window.location.href = "/builder";
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    fileLabel.textContent = `Selected: ${fileInput.files[0].name}`;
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
    fileLabel.textContent = `Selected: ${e.dataTransfer.files[0].name}`;
  }
});

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", () => {
    fileInput.value = "";
    fileLabel.textContent = "Select a PDF, DOCX, or TXT file, or drop it here";
    resumeText.value = SAMPLES[btn.dataset.sample] || "";
    errorMsg.hidden = true;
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

function renderResults(data) {
  const { classification, parsed } = data;
  emptyState.hidden = true;
  resultsContent.hidden = false;

  document.getElementById("predictedDomain").textContent = classification.predicted_domain;
  document.getElementById("predictedConfidence").textContent = `${(classification.confidence * 100).toFixed(1)}%`;

  document.getElementById("probBars").innerHTML = classification.probabilities
    .map((p) => {
      const pct = (p.confidence * 100).toFixed(1);
      return `
        <div class="prob-row">
          <span>${escapeHtml(p.domain)}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <span>${pct}%</span>
        </div>`;
    })
    .join("");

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

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorMsg.hidden = true;
  lastPayload = null;
  openInBuilder.hidden = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "Parsing...";

  try {
    let response;
    if (fileInput.files.length > 0) {
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      response = await fetch("/api/parse", { method: "POST", body: fd });
    } else {
      response = await fetch("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: resumeText.value }),
      });
    }
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "Parsing failed.");
    }
    renderResults(payload);
    lastPayload = payload;
    openInBuilder.hidden = false;
  } catch (err) {
    errorMsg.textContent = err.message;
    errorMsg.hidden = false;
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Parse Resume";
  }
});
