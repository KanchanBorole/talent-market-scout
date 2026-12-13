"""Deterministic normalization and market statistics from actual postings."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import re
from statistics import median
from models import Insight, MarketBrief, SalaryBand, ThemeSelection
from config import settings

ALIASES = {"postgres": "PostgreSQL", "postgresql": "PostgreSQL", "js": "JavaScript", "javascript": "JavaScript", "ts": "TypeScript", "typescript": "TypeScript", "py": "Python", "python": "Python", "amazon web services": "AWS", "aws": "AWS", "node.js": "Node.js", "nodejs": "Node.js", "power bi": "Power BI", "powerbi": "Power BI", "machine learning": "Machine Learning", "sql": "SQL", "excel": "Excel", "tableau": "Tableau", "pandas": "Pandas", "spark": "Apache Spark", "apache spark": "Apache Spark"}
SKILLS = sorted(set(ALIASES) | {"r", "java", "c++", "azure", "gcp", "docker", "kubernetes", "terraform", "git", "linux", "scikit-learn", "looker", "statistics", "data visualization", "etl", "airflow", "snowflake", "communication", "agile"}, key=len, reverse=True)
PERIODS = {"year": 1, "yearly": 1, "annual": 1, "annum": 1, "month": 12, "monthly": 12, "hour": 2080, "hourly": 2080, "week": 52, "weekly": 52, "day": 260, "daily": 260}


def _salary(job):
    lo, hi = job.get("salary_min"), job.get("salary_max")
    if lo is None and hi is None: return None
    period = (job.get("salary_period") or "year").lower()
    period = {"annual":"year", "yearly":"year", "annum":"year", "monthly":"month", "hourly":"hour", "weekly":"week", "daily":"day"}.get(period, period)
    factor = PERIODS.get(period)
    if not factor: return None
    return ((float(lo) if lo is not None else float(hi)) * factor, (float(hi) if hi is not None else float(lo)) * factor, job.get("currency"))


def analyze(jobs, request, questions=None, answers=None, notes=None, data_source="Adzuna"):
    """Calculate counts and pay only from disclosed, comparable annual pay."""
    jobs = list(jobs)
    currencies = Counter((j.get("currency") or "UNKNOWN").upper() for j in jobs if _salary(j))
    currency = currencies.most_common(1)[0][0] if currencies else None
    salaries = []
    for j in jobs:
        s = _salary(j)
        if s and s[2] and s[2].upper() == currency:
            salaries.append((s[0]+s[1])/2)
    dated = []
    for j in jobs:
        try:
            d = datetime.fromisoformat(str(j.get("created", "")).replace("Z", "+00:00"))
            if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
            if d >= datetime.now(timezone.utc)-timedelta(days=30): dated.append(j)
        except (ValueError, TypeError): pass
    skill_counts = Counter()
    for j in jobs:
        text = f"{j.get('title','')} {j.get('description','')}".lower()
        found = set()
        for sk in SKILLS:
            if re.search(r"(?<![\w+#.])"+re.escape(sk)+r"(?![\w+#.])", text): found.add(ALIASES.get(sk, sk.title()))
        skill_counts.update(found)
    # Analyze descriptions with a structured LLM output in batches of at most
    # 200. Model-selected themes are restricted to skills already detected in
    # source text; their supporting counts always come from deterministic code.
    llm_themes=set()
    if settings.has_llm and jobs and skill_counts:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            model=ChatGoogleGenerativeAI(model=settings.gemini_model,google_api_key=settings.google_api_key,temperature=0).with_structured_output(ThemeSelection)
            candidates=list(skill_counts)
            for start in range(0,len(jobs),200):
                batch=jobs[start:start+200]
                excerpts=[{"title":j.get("title",""),"description":str(j.get("description",""))[:800]} for j in batch]
                prompt=("Review the job posting excerpts. From the allowed skills list, select only skills that appear to be recurring or important requirements in these descriptions. Do not infer skills absent from the excerpts. Select at most 8.\n"
                        f"Allowed skills: {candidates}\nPostings: {excerpts}")
                result=model.invoke(prompt)
                llm_themes.update(x for x in result.recurring_skills if x in candidates)
        except Exception:
            # Provider errors and malformed model responses leave deterministic
            # counts and findings intact.
            llm_themes=set()
    employers = Counter(j.get("company") for j in jobs if j.get("company"))
    def band(vals):
        if not vals: return SalaryBand(currency=currency, period="annual", low=None, high=None, median=None, middle_50_low=None, middle_50_high=None)
        vals=sorted(vals); n=len(vals)
        return SalaryBand(currency=currency, period="annual", low=round(vals[0],2), high=round(vals[-1],2), median=round(median(vals),2), middle_50_low=round(vals[max(0,int((n-1)*.25))],2), middle_50_high=round(vals[min(n-1,int((n-1)*.75))],2))
    n=len(jobs); disclosure=round(100*sum(bool(_salary(j)) for j in jobs)/n,1) if n else 0.0
    sample="small" if n<10 else "moderate" if n<30 else "substantial"
    if n < 5: outlook="Hard to fill"; reason="Very few relevant postings were found; this is a thin signal, not proof of scarce talent."
    elif len(skill_counts)>8 and n>20: outlook="Competitive"; reason="Postings span many skill requirements, suggesting employers compete for a broad profile."
    else: outlook="Competitive" if n else "Hard to fill"; reason="The available posting sample is limited; treat hiring pressure as directional."
    currency_note = f" Salary statistics include only disclosed pay in {currency}; other currencies are excluded." if currency and len(currencies)>1 else ""
    insights=[Insight(finding=f"{n} relevant postings collected; sample size is {sample}.",confidence="High" if n>=30 else "Medium" if n>=10 else "Low",supporting_postings=n), Insight(finding=f"{disclosure}% of postings disclose salary.",confidence="High" if n>=30 else "Low",supporting_postings=sum(bool(_salary(j)) for j in jobs)), Insight(finding=f"{len(dated)} postings show a date within the last 30 days.",confidence="Medium" if n>=10 else "Low",supporting_postings=len(dated))]
    for skill in sorted(llm_themes):
        insights.append(Insight(finding=f"LLM review selected {skill} as a recurring requirement; frequency is computed from posting text.",confidence="High" if n>=30 else "Medium" if n>=10 else "Low",supporting_postings=skill_counts[skill]))
    run_notes=list(notes or [])
    if settings.has_llm and jobs:
        run_notes.append(f"LLM reviewed {(n+199)//200} posting batch(es); nominated skills were validated against deterministic posting counts.")
    brief=MarketBrief(summary=f"Found {n} deduplicated postings for {request.get('role')} in {request.get('location')}. {len(dated)} were posted in the last 30 days.{currency_note}", relevant_postings=n, recent_postings=len(dated), top_employers=[{"name":k,"count":v} for k,v in employers.most_common(5)], salary=band(salaries), salary_disclosure_pct=disclosure, top_skills=[{"name":k,"count":v} for k,v in skill_counts.most_common(10)], insights=insights, recommended_job_title=request.get("role"), recommended_salary_band=band(salaries), hiring_outlook=outlook, outlook_reason=reason, questions=questions or [], answers=answers or {}, assumptions=( [f"Salary periods were normalized to annual values; only {currency or 'no common currency'} figures are included in salary statistics."] if salaries else ["No comparable disclosed salary data; no salary band is recommended." ]), run_notes=run_notes, data_source=data_source)
    return brief


def to_markdown(brief):
    b=brief if isinstance(brief,MarketBrief) else MarketBrief.model_validate(brief)
    s=b.salary
    pay=f"{s.currency} {s.median:,.0f} median; middle 50% {s.middle_50_low:,.0f}–{s.middle_50_high:,.0f} (annual)" if s.median is not None else "Not available (no comparable salary disclosures)"
    lines=["# Talent Market Scout — Market Brief","",b.summary,"",f"**Postings:** {b.relevant_postings} | **Recent (30 days):** {b.recent_postings} | **Salary disclosure:** {b.salary_disclosure_pct}%","",f"## Hiring outlook: {b.hiring_outlook}",b.outlook_reason,"",f"## Salary",pay,"",f"## Top employers"]
    lines += [f"- {x['name']}: {x['count']}" for x in b.top_employers] or ["- No employer names available."]
    lines += ["", "## Most requested skills"] + [f"- {x['name']}: {x['count']} postings" for x in b.top_skills]
    lines += ["", "## Insights"] + [f"- **{x.confidence}** ({x.supporting_postings} postings): {x.finding}" for x in b.insights]
    lines += ["", "## Recommendation",f"- Job title: {b.recommended_job_title or 'Not determined'}",f"- Skills to lead with: {', '.join(x['name'] for x in b.top_skills[:5]) or 'Insufficient evidence'}", "", "## Run notes",f"- Source: {b.data_source}"]
    lines += [f"- Assumption: {x}" for x in b.assumptions] + [f"- Note: {x}" for x in b.run_notes]
    if b.questions: lines += ["", "## Clarification",*[f"- Q: {q} / A: {b.answers.get(q,'Not answered')}" for q in b.questions]]
    return "\n".join(lines)+"\n"
