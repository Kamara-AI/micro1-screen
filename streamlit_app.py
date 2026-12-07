"""
SCREEN Demo — Streamlit frontend for the SCREEN CV screening pipeline.

WHY: SCREEN is a backend-only LangGraph agent. This Streamlit app gives
visitors a browser-based way to run the full 10-node pipeline, see structured
verdicts, and understand how evidence-based screening differs from keyword
matching or naive LLM calls.

HOW: Imports the pipeline runner directly (no API layer). Two text areas for
CV and JD, a "Screen Candidate" button, and structured output rendering.
Pre-built examples let visitors demo without pasting their own data.
"""

import asyncio
import io
import uuid
from typing import Any

import streamlit as st

# ---------------------------------------------------------------------------
# File upload helpers
# ---------------------------------------------------------------------------
def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from a PDF file."""
    from PyPDF2 import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract plain text from a DOCX file."""
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs).strip()


def extract_text_from_upload(uploaded_file) -> str | None:
    """Extract text from an uploaded PDF, DOCX, or TXT file."""
    if uploaded_file is None:
        return None
    file_bytes = uploaded_file.read()
    name = uploaded_file.name.lower()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif name.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    elif name.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="replace").strip()
    return None


# ---------------------------------------------------------------------------
# Page config — must be first Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SCREEN — CV Screening Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS — dark, minimal, professional
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Verdict banners */
    .verdict-strong-yes { background: #0d6e3a; color: #fff; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }
    .verdict-yes { background: #1a7f4b; color: #fff; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }
    .verdict-ambiguous { background: #b8860b; color: #fff; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }
    .verdict-no { background: #c0392b; color: #fff; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }
    .verdict-strong-no { background: #7b241c; color: #fff; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }
    .verdict-escalate { background: #d4ac0d; color: #000; padding: 1rem 1.5rem; border-radius: 8px; text-align: center; font-size: 1.5rem; font-weight: 700; }

    /* Tier badges */
    .tier-a { background: #0d6e3a; color: #fff; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.85rem; }
    .tier-b { background: #2874a6; color: #fff; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.85rem; }
    .tier-c { background: #b8860b; color: #fff; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.85rem; }
    .tier-d { background: #c0392b; color: #fff; padding: 2px 8px; border-radius: 4px; font-weight: 600; font-size: 0.85rem; }

    /* Severity badges */
    .severity-critical { color: #e74c3c; font-weight: 700; }
    .severity-moderate { color: #f39c12; font-weight: 600; }
    .severity-minor { color: #95a5a6; }
    .severity-high { color: #e74c3c; font-weight: 700; }
    .severity-medium { color: #f39c12; font-weight: 600; }
    .severity-low { color: #95a5a6; }

    /* Metric cards */
    .metric-card { border: 1px solid #333; border-radius: 8px; padding: 1rem; text-align: center; }
    .metric-value { font-size: 2rem; font-weight: 700; }
    .metric-label { font-size: 0.85rem; color: #aaa; }

    /* Section dividers */
    .section-divider { border-top: 1px solid #333; margin: 1.5rem 0; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Pre-built examples
# ---------------------------------------------------------------------------
EXAMPLES: dict[str, dict[str, Any]] = {
    "-- Select an example --": {
        "cv": "",
        "jd": "",
        "seniority": "senior",
        "role_type": "engineering",
        "hard_requirements": "",
    },
    "Strong YES — Senior SWE (Fintech)": {
        "cv": """AMARA OSEI-BONSU
GitHub: github.com/aosei-bonsu | LinkedIn: linkedin.com/in/amara-ob
London, UK | amara.ob@protonmail.com

SUMMARY
Backend-first software engineer with 8 years building payment infrastructure, fraud detection
pipelines, and developer-facing APIs at fintech companies. Two promotions in 5 years at
Stripe. Shipped features that process $2B+ annually. Maintain two open-source Python libraries
with 1,400+ combined GitHub stars.

EXPERIENCE

Senior Software Engineer — Monzo Bank, London
Jan 2022 – Present (2 years 8 months)
- Redesigned the real-time fraud scoring service to handle 40K TPS (from 12K), enabling
  Monzo to process Black Friday 2023 peak load without throttling for the first time
- Led a 4-person squad to migrate 11 legacy card-processing microservices from Python 2.7
  to Python 3.11, reducing production incident rate by 34% over 6 months post-migration
- Architected a new event-sourced ledger reconciliation service in Go; cut overnight batch
  reconciliation time from 4h 20m to 23 minutes
- Mentored 3 junior engineers; two promoted to mid-level within 18 months

Software Engineer II to Senior Software Engineer — Stripe, San Francisco / Remote
Mar 2017 – Dec 2021 (4 years 10 months)
- Promoted from SWE II to Senior SWE in 22 months (median at Stripe: 36 months)
- Owned the Radar fraud rules engine API surface — 12K merchant integrations, 99.97% uptime
  over 24 months
- Built the self-serve rules testing sandbox that reduced merchant onboarding time from
  avg. 11 days to 3 days; feature shipped to GA in Q4 2019
- Reduced Radar API p99 latency from 280ms to 47ms by replacing synchronous DB reads with
  a pre-computed feature cache (Redis); presented approach at StripeConf 2020

Software Engineer — Paystack, Lagos (acquired by Stripe 2020)
Aug 2015 – Feb 2017 (1 year 6 months)
- Built the first version of the bulk transfer API, which handled KES 500M+ in disbursements
  in its first 6 months
- Implemented idempotency keys across 6 payment endpoints, eliminating duplicate payment bugs
- Introduced structured logging (structlog) across the backend

OPEN SOURCE
- pyfixtures: Pytest fixture helper for async database tests — 820 stars, 47 contributors
- redis-lock-py: Distributed lock implementation for Python — 610 stars, 14K monthly downloads

EDUCATION
BSc Computer Science — University of Ghana, Accra, 2015

SKILLS
Python (expert), Go (proficient), Kafka, Redis, PostgreSQL, Kubernetes, Terraform,
AWS (ECS, RDS, ElastiCache), gRPC, OpenTelemetry, Datadog, pytest, structlog""",
        "jd": """Senior Software Engineer — Payments Infrastructure
ClearLedger (Series B, $42M raised), London (Hybrid)

ClearLedger is building the financial operating system for SMEs across East Africa and the UK.
We process 180M GBP/month in cross-border payments. We are Series B and scaling our engineering
team from 18 to 35 engineers over the next 12 months.

THE ROLE
You will own core components of our payment processing pipeline — from API design through to
ledger consistency guarantees. This is a high-ownership role: you will ship independently, review
your peers' most complex PRs, and contribute to architecture decisions.

REQUIREMENTS (hard)
- Minimum 5 years backend engineering
- Experience with financial systems or regulated data handling
- Python or Go proficiency — we use both

WHAT WE ARE LOOKING FOR
- Quantified track record of improving system performance or reliability
- Experience designing for scale, not just shipping features
- Comfort in a high-autonomy, low-process environment""",
        "seniority": "senior",
        "role_type": "engineering",
        "hard_requirements": "minimum 5 years backend engineering\nexperience with financial systems or regulated data\nPython or Go proficiency",
    },
    "ESCALATE — Date Contradiction (Data Engineer)": {
        "cv": """PRIYA NAIR
priya.nair.eng@gmail.com | linkedin.com/in/priya-nair-swe | Bangalore, India

SUMMARY
Software engineer with 6 years building data infrastructure and real-time analytics platforms
for fast-growing startups. Joined DataSync as employee #3 when CEO Marcus Farrell founded the
company in 2019 — grew with it from seed to Series A. Strong Python and Spark background.

EXPERIENCE

Senior Data Engineer — DataSync Analytics, Bangalore
2018 – 2022 (4 years)
- Led the design of DataSync's core ingestion pipeline using Apache Kafka and Spark Streaming;
  pipeline handles 15TB/day at peak
- Built the customer-facing metrics API (Python/FastAPI) used by 80+ enterprise clients
- Reduced end-of-day reconciliation job runtime from 6 hours to 40 minutes
- Mentored 2 junior data engineers; both moved into senior roles
- Managed migration from on-prem Hadoop cluster to AWS EMR, saving $180K/year

Data Engineer — Zepto Analytics, Mumbai
2016 – 2018 (2 years)
- Built ETL pipelines for e-commerce transaction data (Python, Airflow, Redshift)
- Automated reporting for 12 business dashboards, saving ~15 hours/week of analyst time
- Introduced data quality monitoring using Great Expectations

EDUCATION
B.Tech Computer Science — NIT Trichy, 2016

SKILLS
Python, Apache Spark, Kafka, Airflow, Redshift, AWS (EMR, S3, Glue), dbt, FastAPI,
PostgreSQL, Docker, Terraform, Great Expectations, Pandas""",
        "jd": """Senior Data Engineer — Real-Time Analytics
Flowmetrics (Series A, $18M raised), Bangalore / Remote

Flowmetrics builds real-time analytics infrastructure for D2C brands. Our platform ingests
event streams from 200+ brands and produces sub-second insights dashboards. 22 engineers.

THE ROLE
You will own the reliability and performance of our data ingestion and transformation layer.

REQUIREMENTS
- 4+ years data engineering experience
- Production experience with Kafka, Spark, or Flink
- Python proficiency (data engineering context)
- Experience on AWS data stack (EMR, Glue, S3, or equivalent)""",
        "seniority": "senior",
        "role_type": "data",
        "hard_requirements": "4+ years data engineering experience\nproduction Kafka or Spark experience\nPython proficiency",
    },
    "YES — Non-Linear Path (Teacher to SWE)": {
        "cv": """GRACE MUTHONI KARIUKI
Nairobi, Kenya | grace.muthoni.dev@gmail.com | github.com/grace-mdev

SUMMARY
Software engineer and former primary school teacher with 3 years in professional software
development. Transitioned into tech through Moringa School (Nairobi) after 4 years in
the classroom. Currently building patient-facing features at a health tech startup.
3 shipped portfolio projects with real users.

EXPERIENCE

Software Engineer (Mid-Level) — AfyaDigital, Nairobi
Mar 2023 – Present (1 year 5 months)
- Own the patient appointment booking flow (React Native + Node.js backend); 12,000 MAU
- Reduced appointment no-show rate from 34% to 21% with SMS reminder feature
- Built admin dashboard for clinic coordinators; cut weekly reporting time from 4h to 20min
- Proposed and shipped "plain language" consent flow — reduced patient abandonment by 28%

Junior Software Developer — Kazi Tech, Nairobi
Sep 2021 – Feb 2023 (1 year 6 months)
- Built 3 features for a job-matching web app (Django + React)
- Maintained PostgreSQL schema and wrote migrations for 4 schema iterations
- Raised test coverage from 41% to 68%

Primary School Teacher — St. Francis of Assisi Primary School, Nyeri
2017 – 2021 (4 years)
- Taught Science and Mathematics to Grades 4–7
- Piloted peer-teaching programme — improved Science scores by 18%
- School ICT coordinator in final year; trained 12 teachers on digital tools

EDUCATION
Full-Stack Bootcamp — Moringa School, Nairobi, 2021
B.Ed (Science) — Kenyatta University, 2016

PORTFOLIO
- MathBridge (mathbridge.co.ke): Adaptive maths practice tool, 340 registered students
- AfyaReminder: OSS SMS appointment reminder library, 60 GitHub stars
- Shule Planner: Lesson planning web app, 150 active users

SKILLS
JavaScript, React, React Native, Node.js, Python, Django, PostgreSQL, Git,
Africa's Talking API, REST APIs, pytest, basic AWS (S3, EC2)""",
        "jd": """Software Engineer (Mid-Level) — Learning Experience
Elimu.io (Seed, $2.4M raised), Nairobi (Hybrid)

Elimu.io builds adaptive learning software for primary and secondary schools across
East Africa. 85,000 learners in Kenya, Uganda, and Rwanda. 9-person team (5 engineers).

THE ROLE
Build the learner-facing features that students interact with daily. React Native mobile
screens, backend APIs in Node.js, and occasional data pipelines for the adaptive engine.

REQUIREMENTS
- 2+ years professional software development experience
- React or React Native proficiency
- Experience with a backend framework (Node.js, Django, or similar)
- Comfortable in a small team with high ownership

NICE TO HAVE
- Background in education, teaching, or edtech domain
- Experience building for low-bandwidth mobile environments (Africa context)
- Portfolio projects with real users""",
        "seniority": "mid",
        "role_type": "engineering",
        "hard_requirements": "2+ years professional software development\nReact or React Native proficiency\nbackend framework experience",
    },
}


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("SCREEN")
    st.caption("Structured Candidate Reasoning and Evaluation Engine")

    st.markdown("---")

    st.markdown("### Evidence Tier Legend")
    st.markdown("""
| Tier | Meaning | Weight |
|------|---------|--------|
| **A** — Verified | Externally corroborated (GitHub, public records) | 1.0 |
| **B** — Stated | Specific, plausible, verifiable in principle | 0.7 |
| **C** — Vague | Unverifiable or generic claim | 0.1 |
| **D** — Contradicted | Directly conflicts with other evidence | -1.5 |
""")

    st.markdown("---")

    st.markdown("### Verdict Bands")
    st.markdown("""
| Verdict | Confidence |
|---------|-----------|
| **STRONG YES** | >= 86% |
| **YES** | 65 -- 85% |
| **AMBIGUOUS** | 45 -- 64% |
| **NO** | 25 -- 44% |
| **STRONG NO** | < 25% |
| **ESCALATE** | Critical contradiction / bias flag |
""")

    st.markdown("---")

    st.markdown("### Pipeline Architecture")
    st.markdown("""
10-node LangGraph state machine:

1. **Structural precheck** (deterministic)
2. **Parse candidate** (LLM Tier 1)
3. **Tier 1 prefilter** (deterministic)
4. **Extract evidence** (LLM Tier 2)
5. **Verify claims** (external search)
6. **Analyze fit** (LLM Tier 2)
7. **Detect bias** (LLM Tier 2)
8. **Make decision** (deterministic)
9. **Build human brief** (LLM Tier 2)
10. **Candidate feedback** (LLM Tier 1)
""")

    st.markdown("---")
    st.markdown(
        "Built by [Brian Kamara](https://github.com/Kamara-AI) "
        "for the micro1 Agentic Workflows Hackathon."
    )


# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
st.title("SCREEN — CV Screening Demo")
st.markdown(
    "Paste a CV and job description below, or select a pre-built example. "
    "SCREEN will run the full 10-node pipeline and return a structured verdict "
    "with evidence tiers, fit analysis, contradiction detection, and candidate feedback."
)

# Example selector
example_choice = st.selectbox("Load a pre-built example", list(EXAMPLES.keys()))
example = EXAMPLES[example_choice]

# Input columns
col_cv, col_jd = st.columns(2)

with col_cv:
    cv_upload = st.file_uploader(
        "Upload CV (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"],
        key="cv_upload",
    )
    cv_from_file = extract_text_from_upload(cv_upload) if cv_upload else None
    if cv_from_file:
        st.success(f"Extracted {len(cv_from_file):,} characters from {cv_upload.name}")
    cv_text = st.text_area(
        "Candidate CV (plain text)",
        value=cv_from_file or example["cv"],
        height=400,
        placeholder="Paste the candidate's CV here, or upload a file above...",
    )

with col_jd:
    jd_upload = st.file_uploader(
        "Upload JD (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"],
        key="jd_upload",
    )
    jd_from_file = extract_text_from_upload(jd_upload) if jd_upload else None
    if jd_from_file:
        st.success(f"Extracted {len(jd_from_file):,} characters from {jd_upload.name}")
    jd_text = st.text_area(
        "Job Description",
        value=jd_from_file or example["jd"],
        height=400,
        placeholder="Paste the job description here, or upload a file above...",
    )

# Configuration row
col_sen, col_role, col_hard = st.columns(3)

with col_sen:
    seniority = st.selectbox(
        "Role seniority",
        ["junior", "mid", "senior", "staff", "executive"],
        index=["junior", "mid", "senior", "staff", "executive"].index(example["seniority"]),
    )

with col_role:
    role_type = st.selectbox(
        "Role type",
        ["engineering", "product", "data", "design", "operations", "other"],
        index=["engineering", "product", "data", "design", "operations", "other"].index(
            example["role_type"]
        ),
    )

with col_hard:
    hard_reqs_text = st.text_area(
        "Hard requirements (one per line)",
        value=example["hard_requirements"],
        height=100,
        placeholder="e.g.\nminimum 5 years backend engineering\nPython proficiency",
    )


# ---------------------------------------------------------------------------
# Run pipeline
# ---------------------------------------------------------------------------
def get_verdict_css_class(verdict: str) -> str:
    """Map verdict string to CSS class name."""
    mapping = {
        "STRONG_YES": "verdict-strong-yes",
        "YES": "verdict-yes",
        "AMBIGUOUS": "verdict-ambiguous",
        "NO": "verdict-no",
        "STRONG_NO": "verdict-strong-no",
        "ESCALATE": "verdict-escalate",
    }
    return mapping.get(verdict, "verdict-ambiguous")


def get_tier_badge(tier: str) -> str:
    """Return HTML badge for a signal tier."""
    return f'<span class="tier-{tier.lower()}">Tier {tier}</span>'


def get_severity_span(severity: str) -> str:
    """Return HTML span for a severity level."""
    return f'<span class="severity-{severity}">{severity.upper()}</span>'


def render_results(state: dict[str, Any]) -> None:
    """Render the full pipeline output in a structured layout."""
    decision = state.get("decision")
    if decision is None:
        error_node = state.get("error_node", "unknown")
        error_msg = state.get("error_message", "No error message available")
        st.error(f"Pipeline error at node `{error_node}`: {error_msg}")
        # Still show trajectory if available
        trajectory = state.get("trajectory", [])
        if trajectory:
            with st.expander("Partial trajectory (debug)", expanded=False):
                for entry in trajectory:
                    st.markdown(f"**{entry.node}** ({entry.duration_ms}ms) — {entry.output_summary}")
        return

    verdict = decision.verdict
    confidence = decision.confidence_pct

    # ── Verdict banner ────────────────────────────────────────────────────
    css_class = get_verdict_css_class(verdict)
    st.markdown(
        f'<div class="{css_class}">{verdict} &mdash; {confidence:.1f}% confidence</div>',
        unsafe_allow_html=True,
    )

    st.markdown("")

    # ── Key metrics row ───────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Confidence", f"{confidence:.1f}%")
    with m2:
        st.metric("Tier processed", f"Tier {decision.tier_processed}")
    with m3:
        st.metric("Cost", f"${decision.estimated_cost_usd:.4f}")
    with m4:
        st.metric("Time", f"{decision.processing_time_ms}ms")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ── Primary evidence ──────────────────────────────────────────────────
    st.subheader("Primary Evidence")
    for i, evidence_line in enumerate(decision.primary_evidence, 1):
        st.markdown(f"**{i}.** {evidence_line}")

    if decision.escalation_reason:
        st.warning(f"**Escalation reason:** {decision.escalation_reason}")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ── Evidence bundle ───────────────────────────────────────────────────
    evidence_bundle = state.get("evidence_bundle")
    if evidence_bundle is not None:
        st.subheader("Evidence Bundle")

        # Claims table
        if evidence_bundle.claims:
            with st.expander(f"Claims ({len(evidence_bundle.claims)})", expanded=True):
                for claim in evidence_bundle.claims:
                    tier_badge = get_tier_badge(claim.tier)
                    st.markdown(
                        f"{tier_badge} &nbsp; **{claim.text}**  \n"
                        f"<small style='color:#888'>Source: {claim.source_location} | "
                        f"Weight: {claim.confidence_weight}</small>",
                        unsafe_allow_html=True,
                    )
                    if claim.verification is not None:
                        v = claim.verification
                        icon = "verified" if v.found else "not found"
                        st.markdown(
                            f"&nbsp;&nbsp;&nbsp;&nbsp;Verification ({v.source}): "
                            f"**{icon}** — {v.summary}"
                            + (f" [{v.tier_change}]" if v.tier_change else ""),
                        )
                    st.markdown("")

        # Contradictions
        if evidence_bundle.contradictions:
            with st.expander(
                f"Contradictions ({len(evidence_bundle.contradictions)})", expanded=True
            ):
                for c in evidence_bundle.contradictions:
                    sev = get_severity_span(c.severity)
                    st.markdown(
                        f"{sev} **{c.contradiction_type}**  \n"
                        f"Claim A: _{c.claim_a}_  \n"
                        f"Claim B: _{c.claim_b}_  \n"
                        f"{c.explanation}",
                        unsafe_allow_html=True,
                    )
                    st.markdown("")

        # Silence flags
        if evidence_bundle.silence_flags:
            with st.expander(
                f"Silence flags ({len(evidence_bundle.silence_flags)})", expanded=False
            ):
                for sf in evidence_bundle.silence_flags:
                    sev = get_severity_span(sf.severity)
                    st.markdown(
                        f"{sev} **{sf.expected_signal}**  \n{sf.absence_interpretation}",
                        unsafe_allow_html=True,
                    )
                    st.markdown("")

        # Builder vs Maintainer
        st.markdown(
            f"**Builder/Maintainer:** {evidence_bundle.builder_maintainer_verdict.upper()}"
        )
        col_b, col_m = st.columns(2)
        with col_b:
            if evidence_bundle.builder_signals:
                st.markdown("**Builder signals:**")
                for s in evidence_bundle.builder_signals:
                    st.markdown(f"- {s}")
        with col_m:
            if evidence_bundle.maintainer_signals:
                st.markdown("**Maintainer signals:**")
                for s in evidence_bundle.maintainer_signals:
                    st.markdown(f"- {s}")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ── Fit analysis ──────────────────────────────────────────────────────
    fit = state.get("fit_analysis")
    if fit is not None:
        st.subheader("Fit Analysis")

        # Dimension scores as progress bars
        dimensions = [
            ("Technical Fit", fit.technical_fit, fit.technical_fit_rationale),
            ("Experience Level Fit", fit.experience_level_fit, fit.experience_level_rationale),
            ("Learning Velocity", fit.learning_velocity_score, fit.learning_velocity_rationale),
            ("Builder/Maintainer", fit.builder_maintainer_score, "1.0 = pure builder, 0.0 = pure maintainer"),
        ]

        for label, score, rationale in dimensions:
            col_label, col_bar = st.columns([1, 3])
            with col_label:
                st.markdown(f"**{label}**")
                st.caption(f"{score:.0%}")
            with col_bar:
                st.progress(score)
                st.caption(rationale)

        st.markdown(f"**Composite fit score:** {fit.composite_fit_score:.0%}")
        st.markdown(f"**Career shape:** {fit.career_shape}")
        st.markdown(f"**Career velocity:** {fit.career_velocity}")

        # Flags
        if fit.role_specific_green_flags:
            with st.expander("Green flags"):
                for f in fit.role_specific_green_flags:
                    st.markdown(f"- {f}")
        if fit.role_specific_red_flags:
            with st.expander("Red flags"):
                for f in fit.role_specific_red_flags:
                    st.markdown(f"- {f}")
        if fit.non_obvious_fit_signals:
            with st.expander("Non-obvious fit signals"):
                for f in fit.non_obvious_fit_signals:
                    st.markdown(f"- {f}")
        if fit.bias_flags:
            st.error("**Bias flags detected:**")
            for f in fit.bias_flags:
                st.markdown(f"- {f}")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ── Human brief (escalation only) ─────────────────────────────────────
    brief = state.get("human_brief")
    if brief is not None:
        st.subheader("Human Brief (Escalation Package)")
        st.info(f"**Category:** {brief.escalation_category}")
        st.markdown(brief.summary)

        col_know, col_cant = st.columns(2)
        with col_know:
            st.markdown("**What we know:**")
            for item in brief.what_we_know:
                st.markdown(f"- {item}")
        with col_cant:
            st.markdown("**What we cannot verify:**")
            for item in brief.what_we_cannot_verify:
                st.markdown(f"- {item}")

        st.markdown("**Verification tasks:**")
        for task in brief.verification_tasks:
            st.markdown(f"1. {task}")

        st.markdown(f"**First question to ask:** _{brief.first_question}_")
        st.markdown(f"**Risk to probe:** _{brief.risk_to_probe}_")

        if brief.suggested_interview_questions:
            with st.expander("Suggested interview questions"):
                for q in brief.suggested_interview_questions:
                    st.markdown(f"- {q}")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ── Candidate feedback ────────────────────────────────────────────────
    feedback = state.get("candidate_feedback")
    if feedback is not None:
        st.subheader("Candidate Feedback")
        st.markdown(f"**Genuine strength:** {feedback.genuine_strength}")
        st.markdown(f"**Gap for this role:** {feedback.gap_for_this_role}")
        if feedback.encouragement:
            st.markdown(f"**Encouragement:** {feedback.encouragement}")

    # ── Trajectory (debug/audit) ──────────────────────────────────────────
    trajectory = state.get("trajectory", [])
    if trajectory:
        with st.expander("Pipeline trajectory (audit trail)", expanded=False):
            for entry in trajectory:
                col_node, col_outcome, col_time = st.columns([2, 3, 1])
                with col_node:
                    st.markdown(f"**{entry.node}**")
                with col_outcome:
                    st.markdown(entry.output_summary)
                with col_time:
                    st.markdown(f"{entry.duration_ms}ms")

    # ── Total pipeline cost ───────────────────────────────────────────────
    total_cost = state.get("total_cost_usd", 0.0)
    st.caption(f"Total pipeline cost: ${total_cost:.6f}")


# ---------------------------------------------------------------------------
# Screen button
# ---------------------------------------------------------------------------
if st.button("Screen Candidate", type="primary", use_container_width=True):
    # Validate inputs
    if not cv_text or len(cv_text.strip()) < 50:
        st.error("CV text must be at least 50 characters.")
    elif not jd_text or len(jd_text.strip()) < 50:
        st.error("Job description must be at least 50 characters.")
    else:
        hard_reqs = [r.strip() for r in hard_reqs_text.strip().split("\n") if r.strip()]
        candidate_id = f"demo-{uuid.uuid4().hex[:8]}"

        try:
            from screen.schemas.input import ScreeningInput

            screening_input = ScreeningInput(
                candidate_id=candidate_id,
                cv_text=cv_text.strip(),
                job_description=jd_text.strip(),
                role_seniority=seniority,
                role_type=role_type,
                hard_requirements=hard_reqs,
            )
        except Exception as e:
            st.error(f"Input validation error: {e}")
            st.stop()

        with st.spinner("Running SCREEN pipeline (10 nodes)... this takes 15-45 seconds."):
            try:
                from screen.agent.runner import screen_candidate

                result = asyncio.run(screen_candidate(screening_input))
                render_results(result)
            except Exception as e:
                st.error(f"Pipeline error: {type(e).__name__}: {e}")
                st.markdown(
                    "This likely means API keys are not configured. "
                    "Set `OPENROUTER_API_KEY` (or `OPENAI_API_KEY` / `GEMINI_API_KEY`) "
                    "in the environment or a `.env` file."
                )
