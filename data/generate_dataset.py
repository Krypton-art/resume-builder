"""Generate a realistic 240-resume dataset across 6 job domains for ML training and CV evaluation."""
from __future__ import annotations

import csv
import random
from pathlib import Path

SEED = 42

FIRST_NAMES = [
    "Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Neha", "Siddharth", "Kavya",
    "Arjun", "Meera", "Ethan", "Maya", "Lucas", "Elena", "Noah", "Sophia",
    "Daniel", "Chloe", "Liam", "Zara", "Karan", "Ishita", "David", "Hannah",
]
LAST_NAMES = [
    "Sharma", "Patel", "Verma", "Nair", "Kapoor", "Gupta", "Reddy", "Iyer",
    "Chen", "Kim", "Miller", "Garcia", "Nguyen", "Walker", "Brooks", "Bennett",
]
CITIES = [
    "Bengaluru, India", "Hyderabad, India", "Pune, India", "Mumbai, India",
    "San Francisco, CA", "Seattle, WA", "Austin, TX", "New York, NY", "London, UK",
]
UNIVERSITIES = [
    "Indian Institute of Technology Delhi",
    "National Institute of Technology Surathkal",
    "University of California, Berkeley",
    "Georgia Institute of Technology",
    "University of Washington",
    "Vellore Institute of Technology",
    "Delhi Technological University",
    "University of Texas at Austin",
    "Carnegie Mellon University",
    "Birla Institute of Technology and Science",
]
COMPANIES = [
    "Apex Cloud Systems", "Vertex Technologies", "NovaFin Analytics", "PulseHealth Labs",
    "QuantumSoft Inc.", "BlueGrid Digital", "Stratos Commerce", "Helios AI",
    "Cobalt Networks", "Meridian Solutions", "OrbitPay", "VectorLabs",
]

DOMAIN_PROFILES: dict[str, dict] = {
    "Software Engineering": {
        "titles": [
            "Software Engineer", "Backend Developer", "Full Stack Engineer",
            "Senior Software Developer", "Systems Software Engineer",
        ],
        "core_skills": [
            "Python", "Java", "TypeScript", "JavaScript", "Go", "C++", "React",
            "Node.js", "Django", "Flask", "FastAPI", "Spring Boot", "REST APIs",
            "GraphQL", "PostgreSQL", "Redis", "Microservices", "Unit Testing", "Git",
        ],
        "shared_skills": ["Docker", "AWS", "SQL", "CI/CD", "Linux", "Agile", "Kubernetes"],
        "degrees": [
            "B.Tech in Computer Science", "B.S. in Computer Science",
            "M.S. in Software Engineering", "B.E. in Information Technology",
        ],
        "bullets": [
            "Designed and shipped scalable microservices handling {n}k requests per minute with 99.95% uptime.",
            "Refactored legacy monolith API endpoints using {tech1} and {tech2}, cutting p95 latency by {pct}%.",
            "Built automated integration and unit test suites achieving {cov}% code coverage in CI pipelines.",
            "Implemented distributed caching with Redis and optimized PostgreSQL queries to reduce DB load.",
            "Collaborated with product and QA teams to deliver full-stack customer-facing web modules.",
            "Developed asynchronous event consumers and webhook processors with idempotent retry logic.",
        ],
        "summary_templates": [
            "Results-driven {title} with {yrs}+ years building reliable backend services and web applications using {tech1} and {tech2}.",
            "Software engineer focused on clean architecture, API design, database optimization, and high-throughput distributed systems.",
        ],
    },
    "Data Science": {
        "titles": [
            "Data Scientist", "Machine Learning Engineer", "Applied AI Scientist",
            "Senior Data Analyst", "NLP Engineer",
        ],
        "core_skills": [
            "Python", "scikit-learn", "PyTorch", "TensorFlow", "Pandas", "NumPy",
            "NLTK", "spaCy", "XGBoost", "LightGBM", "SQL", "Feature Engineering",
            "Cross-Validation", "A/B Testing", "NLP", "Deep Learning", "Statistics",
            "Jupyter", "Data Visualization", "Matplotlib",
        ],
        "shared_skills": ["Flask", "Docker", "AWS", "Git", "PostgreSQL", "Spark", "REST APIs"],
        "degrees": [
            "M.S. in Data Science", "B.Tech in Computer Science and AI",
            "M.Tech in Machine Learning", "B.S. in Statistics and Mathematics",
        ],
        "bullets": [
            "Trained and evaluated classification models in {tech1} using stratified cross-validation, reaching {cov}% accuracy.",
            "Built end-to-end NLP pipelines with {tech2} and NLTK for tokenization, NER, and document categorization.",
            "Engineered behavioral and TF-IDF features over {n}k records to improve churn prediction F1-score by {pct}%.",
            "Deployed ML inference microservices via Flask and Docker with automated drift monitoring.",
            "Designed and analyzed randomized A/B experiments to measure recommendation ranking uplift.",
            "Cleaned, normalized, and explored large tabular and text datasets using Pandas and SQL.",
        ],
        "summary_templates": [
            "{title} with {yrs}+ years applying statistical modeling, NLP, and machine learning ({tech1}, {tech2}) to solve business problems.",
            "Quantitative specialist experienced in feature engineering, cross-validation, predictive modeling, and production ML APIs.",
        ],
    },
    "DevOps & Cloud": {
        "titles": [
            "DevOps Engineer", "Site Reliability Engineer", "Cloud Infrastructure Engineer",
            "Platform Engineer", "Senior SRE",
        ],
        "core_skills": [
            "AWS", "Kubernetes", "Docker", "Terraform", "Ansible", "Jenkins",
            "GitHub Actions", "Linux", "Bash", "Prometheus", "Grafana", "Helm",
            "CI/CD", "Infrastructure as Code", "Networking", "Load Balancing", "Nginx",
        ],
        "shared_skills": ["Python", "Go", "Git", "PostgreSQL", "Redis", "REST APIs", "Security"],
        "degrees": [
            "B.Tech in Computer Engineering", "B.S. in Information Systems",
            "B.E. in Electronics and Communication", "M.S. in Cloud Computing",
        ],
        "bullets": [
            "Automated multi-region cloud infrastructure provisioning on {tech1} using Terraform modules and {tech2}.",
            "Managed production Kubernetes clusters running 150+ microservices with zero-downtime rolling deploys.",
            "Built observability dashboards in Prometheus and Grafana, reducing mean time to recovery by {pct}%.",
            "Streamlined CI/CD build and release pipelines in GitHub Actions, cutting deployment duration from 40m to 8m.",
            "Implemented automated secret rotation, container scanning, and IAM least-privilege policies.",
            "Authored Python and Bash automation scripts for incident remediation and backup verification.",
        ],
        "summary_templates": [
            "{title} with {yrs}+ years automating cloud infrastructure, Kubernetes orchestration, and resilient CI/CD pipelines.",
            "Reliability-focused engineer specializing in {tech1}, {tech2}, observability, and high-availability Linux environments.",
        ],
    },
    "Product Management": {
        "titles": [
            "Product Manager", "Technical Product Manager", "Senior Product Manager",
            "Associate Product Manager", "Growth Product Manager",
        ],
        "core_skills": [
            "Product Strategy", "Roadmapping", "User Research", "PRDs", "Agile",
            "Scrum", "Jira", "Stakeholder Management", "Go-To-Market", "KPIs",
            "Funnel Analysis", "Prioritization", "Wireframing", "Customer Discovery",
            "Competitive Analysis", "OKRs",
        ],
        "shared_skills": ["SQL", "A/B Testing", "Figma", "Data Visualization", "REST APIs", "Python"],
        "degrees": [
            "MBA in Product & Strategy", "B.Tech in Computer Science",
            "B.A. in Economics", "M.S. in Engineering Management",
        ],
        "bullets": [
            "Owned end-to-end product roadmap for B2B onboarding workflow, increasing activation rate by {pct}%.",
            "Partnered with engineering, design, and data science teams across {n} sprints to ship self-serve billing.",
            "Conducted 40+ customer interviews and synthesized insights into PRDs and prioritized Jira backlogs.",
            "Defined North Star metrics, OKRs, and cohort retention dashboards to guide quarterly planning.",
            "Led pricing and packaging experiment across enterprise tiers, lifting annual recurring revenue.",
            "Coordinated cross-functional launch readiness, sales enablement, and post-launch funnel reviews.",
        ],
        "summary_templates": [
            "{title} with {yrs}+ years leading cross-functional software teams from user discovery through launch and iteration.",
            "Customer-obsessed product leader combining {tech1}, {tech2}, and analytical rigor to drive retention and growth.",
        ],
    },
    "Cybersecurity": {
        "titles": [
            "Security Engineer", "Cybersecurity Analyst", "Application Security Engineer",
            "SOC Analyst", "Penetration Tester",
        ],
        "core_skills": [
            "SIEM", "Splunk", "Penetration Testing", "Vulnerability Assessment",
            "OWASP Top 10", "Burp Suite", "Nmap", "Wireshark", "Incident Response",
            "Threat Modeling", "IAM", "Zero Trust", "Cryptography", "SOC 2", "ISO 27001",
            "SAST", "DAST",
        ],
        "shared_skills": ["Python", "Linux", "Bash", "AWS", "Docker", "Networking", "Git"],
        "degrees": [
            "B.S. in Cybersecurity", "M.S. in Information Security",
            "B.Tech in Computer Science", "B.E. in Network Engineering",
        ],
        "bullets": [
            "Performed web application penetration tests and threat modeling against OWASP Top 10 vulnerabilities.",
            "Automated SAST/DAST security gates in CI pipelines, reducing critical findings before release by {pct}%.",
            "Investigated SIEM alerts in {tech1} and coordinated incident response playbooks across cloud workloads.",
            "Hardened AWS IAM policies, TLS configurations, and container runtime security controls.",
            "Conducted network packet inspection with {tech2} and vulnerability scanning across {n}+ endpoints.",
            "Led technical readiness audits for SOC 2 Type II and ISO 27001 compliance controls.",
        ],
        "summary_templates": [
            "{title} with {yrs}+ years securing cloud applications, automating security testing, and managing incident response.",
            "Security practitioner skilled in {tech1}, {tech2}, vulnerability management, and zero-trust architecture.",
        ],
    },
    "UI/UX Design": {
        "titles": [
            "UI/UX Designer", "Product Designer", "Senior UX Researcher",
            "Interaction Designer", "Design Systems Designer",
        ],
        "core_skills": [
            "Figma", "Sketch", "Adobe XD", "Prototyping", "Wireframing",
            "User Flows", "Design Systems", "Usability Testing", "Information Architecture",
            "Accessibility", "WCAG", "Responsive Design", "Heuristic Evaluation",
            "Typography", "Visual Design", "Journey Mapping",
        ],
        "shared_skills": ["User Research", "HTML", "CSS", "Agile", "Jira", "A/B Testing"],
        "degrees": [
            "B.Des in Interaction Design", "M.Des in Human-Computer Interaction",
            "B.F.A. in Communication Design", "B.S. in Cognitive Science",
        ],
        "bullets": [
            "Redesigned core checkout and dashboard user flows in {tech1}, reducing task drop-off by {pct}%.",
            "Built and documented a multi-brand component design system adhering to WCAG 2.1 AA accessibility.",
            "Conducted moderated usability testing sessions with {n} participants and iterated interactive prototypes.",
            "Created wireframes, high-fidelity mockups, and motion specs for web and mobile applications.",
            "Partnered with frontend engineers to audit UI spacing, typography, and responsive breakpoints.",
            "Synthesized qualitative interview findings into personas and end-to-end customer journey maps.",
        ],
        "summary_templates": [
            "{title} with {yrs}+ years crafting intuitive interfaces, scalable design systems, and research-backed user journeys.",
            "Human-centered designer proficient in {tech1}, {tech2}, interactive prototyping, and accessibility standards.",
        ],
    },
}


_ADJACENT_DOMAINS: dict[str, list[str]] = {
    "Software Engineering": ["Data Science", "DevOps & Cloud"],
    "Data Science": ["Software Engineering", "Product Management"],
    "DevOps & Cloud": ["Software Engineering", "Cybersecurity"],
    "Product Management": ["UI/UX Design", "Data Science"],
    "Cybersecurity": ["DevOps & Cloud", "Software Engineering"],
    "UI/UX Design": ["Product Management", "Software Engineering"],
}


def _build_resume(rng: random.Random, idx: int, category: str) -> str:
    profile = DOMAIN_PROFILES[category]
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    full_name = f"{first} {last}"
    email = f"{first.lower()}.{last.lower()}{idx}@example.com"
    phone = f"+1-555-{rng.randint(200, 999)}-{rng.randint(1000, 9999)}"
    city = rng.choice(CITIES)
    linkedin = f"linkedin.com/in/{first.lower()}-{last.lower()}-{idx}"
    github = f"github.com/{first.lower()}{last.lower()}{idx}"

    # ~18% hybrid/cross-functional resumes borrow title/skills/bullets from an adjacent domain
    is_hybrid = rng.random() < 0.18
    adj_cat = rng.choice(_ADJACENT_DOMAINS[category])
    adj_profile = DOMAIN_PROFILES[adj_cat]

    title = rng.choice(adj_profile["titles"] if (is_hybrid and rng.random() < 0.5) else profile["titles"])
    yrs = rng.randint(1, 9)

    num_core = rng.randint(3, 6) if is_hybrid else rng.randint(5, 8)
    num_shared = rng.randint(3, 5)
    core_sample = rng.sample(profile["core_skills"], k=num_core)
    shared_sample = rng.sample(profile["shared_skills"], k=num_shared)
    adj_skills = rng.sample(adj_profile["core_skills"], k=rng.randint(3, 6) if is_hybrid else rng.randint(0, 2))
    all_skills = list(dict.fromkeys(core_sample + shared_sample + adj_skills))
    rng.shuffle(all_skills)

    tech1, tech2 = core_sample[0], core_sample[1]
    summary_src = adj_profile if (is_hybrid and rng.random() < 0.4) else profile
    summary = rng.choice(summary_src["summary_templates"]).format(
        title=title, yrs=yrs, tech1=tech1, tech2=tech2
    )

    # Experience entries
    comp1, comp2 = rng.sample(COMPANIES, k=2)
    end_yr1 = 2025
    start_yr1 = end_yr1 - max(1, yrs // 2)
    end_yr2 = start_yr1
    start_yr2 = max(2015, end_yr2 - max(1, yrs - (end_yr1 - start_yr1)))

    if is_hybrid:
        bullets = rng.sample(profile["bullets"], k=2) + rng.sample(adj_profile["bullets"], k=2)
    else:
        bullets = rng.sample(profile["bullets"], k=4)
    formatted_bullets = [
        b.format(
            tech1=tech1,
            tech2=tech2,
            n=rng.randint(15, 180),
            pct=rng.randint(18, 55),
            cov=rng.randint(82, 95),
        )
        for b in bullets
    ]

    degree = rng.choice(profile["degrees"])
    university = rng.choice(UNIVERSITIES)
    grad_year = max(2014, start_yr2)
    gpa = round(rng.uniform(3.2, 3.95), 2)

    lines = [
        full_name,
        f"{title} | {city}",
        f"Email: {email} | Phone: {phone}",
        f"LinkedIn: {linkedin} | GitHub: {github}",
        "",
        "SUMMARY",
        summary,
        "",
        "SKILLS",
        ", ".join(all_skills),
        "",
        "EXPERIENCE",
        f"{title} — {comp1} ({start_yr1} - Present)",
        f"- {formatted_bullets[0]}",
        f"- {formatted_bullets[1]}",
        "",
        f"Associate {profile['titles'][0]} — {comp2} ({start_yr2} - {end_yr2})",
        f"- {formatted_bullets[2]}",
        f"- {formatted_bullets[3]}",
        "",
        "EDUCATION",
        f"{degree}, {university} ({grad_year}) | GPA: {gpa}/4.0",
    ]
    return "\n".join(lines)


def generate_dataset(output_path: Path, per_category: int = 40) -> int:
    rng = random.Random(SEED)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str | int]] = []
    idx = 1
    for category in DOMAIN_PROFILES:
        for _ in range(per_category):
            rows.append({
                "id": idx,
                "category": category,
                "text": _build_resume(rng, idx, category),
            })
            idx += 1

    rng.shuffle(rows)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "category", "text"])
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "resumes_dataset.csv"
    total = generate_dataset(out, per_category=40)
    print(f"Generated {total} resumes at {out}")
