"""Lightweight taxonomy data shared by parser and builder contexts.

Must not import spaCy, NLTK, or other heavy runtime dependencies.
"""
from __future__ import annotations

import re

SKILL_TAXONOMY: dict[str, list[str]] = {
    "Languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust",
        "SQL", "Bash", "R", "HTML", "CSS",
    ],
    "ML & NLP": [
        "scikit-learn", "NLTK", "spaCy", "PyTorch", "TensorFlow", "Pandas", "NumPy",
        "XGBoost", "LightGBM", "NLP", "Deep Learning", "Feature Engineering",
        "Cross-Validation", "A/B Testing", "Statistics", "Data Visualization",
        "Matplotlib", "Jupyter",
    ],
    "Web & Frameworks": [
        "Flask", "Django", "FastAPI", "React", "Node.js", "Spring Boot",
        "REST APIs", "GraphQL", "Microservices", "Unit Testing",
    ],
    "Cloud & DevOps": [
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
        "Jenkins", "GitHub Actions", "CI/CD", "Linux", "Prometheus", "Grafana",
        "Helm", "Infrastructure as Code", "Load Balancing", "Nginx", "Git",
        "PostgreSQL", "Redis", "Spark",
    ],
    "Cybersecurity": [
        "SIEM", "Splunk", "Penetration Testing", "Vulnerability Assessment",
        "OWASP Top 10", "Burp Suite", "Nmap", "Wireshark", "Incident Response",
        "Threat Modeling", "IAM", "Zero Trust", "Cryptography", "SOC 2",
        "ISO 27001", "SAST", "DAST", "Networking", "Security",
    ],
    "Product & Design": [
        "Product Strategy", "Roadmapping", "User Research", "PRDs", "Agile",
        "Scrum", "Jira", "Stakeholder Management", "Go-To-Market", "KPIs",
        "Funnel Analysis", "Prioritization", "OKRs", "Competitive Analysis",
        "Customer Discovery", "Figma", "Sketch", "Adobe XD", "Prototyping",
        "Wireframing", "User Flows", "Design Systems", "Usability Testing",
        "Information Architecture", "Accessibility", "WCAG", "Responsive Design",
        "Heuristic Evaluation", "Typography", "Visual Design", "Journey Mapping",
    ],
}

ALIASES: dict[str, tuple[str, str]] = {}
for _category, _items in SKILL_TAXONOMY.items():
    for _skill in _items:
        ALIASES[_skill.lower()] = (_category, _skill)
        compact = re.sub(r"[^a-z0-9+#]+", "", _skill.lower())
        if compact:
            ALIASES.setdefault(compact, (_category, _skill))
