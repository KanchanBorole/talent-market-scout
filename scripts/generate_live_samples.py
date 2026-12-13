"""Run both live Adzuna scenarios and replace fixture samples only after validation.

No fixture import or fallback is used here. Existing sample files remain unchanged
unless both graph runs return verifiable live Adzuna postings.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import os
import re

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from config import credential_status, settings
from langgraph.types import Command
import nodes
import analysis
from graph import build_graph

TARGETS={
    "clear_request": ROOT/"samples"/"clear_request",
    "ambiguous_request": ROOT/"samples"/"ambiguous_request",
}
SAMPLES_README=ROOT/"samples"/"README.md"

def validate_live_result(name, result, expected_role, expected_location):
    if result.get("error"):
        status=f"HTTP {result['api_status']}: " if result.get("api_status") else ""
        raise RuntimeError(f"{name} failed: {status}{result['error']}")
    if result.get("data_source") != "Adzuna":
        raise RuntimeError(f"{name} did not identify Adzuna as its data source.")
    jobs=result.get("jobs") or []
    if not jobs:
        raise RuntimeError(f"{name} returned no postings; existing samples were kept.")
    if result.get("api_query_count",0)<1:
        raise RuntimeError(f"{name} did not record a successful live API query.")
    for idx,job in enumerate(jobs,1):
        job_id=str(job.get("id") or "")
        url=str(job.get("url") or "")
        if not job_id or "fixture" in job_id.lower():
            raise RuntimeError(f"{name} posting {idx} has no valid live Adzuna job ID.")
        if not url.startswith("https://") or "example.invalid" in url.lower():
            raise RuntimeError(f"{name} posting {idx} has no valid HTTPS source URL.")
    if result.get("role")!=expected_role or result.get("location")!=expected_location:
        raise RuntimeError(f"{name} did not finish with the expected role and location.")
    return jobs

def report_markdown(result, provenance):
    from analysis import to_markdown
    text=to_markdown(result["brief"])
    lines=["<!-- LIVE ADZUNA API RESULTS. See provenance below. -->","",text,"","## Source postings"]
    for job in result["jobs"]:
        title=job.get("title") or "Untitled posting"
        company=job.get("company") or "Employer not listed"
        location=job.get("location") or "Location not listed"
        salary=""
        if job.get("salary_min") is not None or job.get("salary_max") is not None:
            currency=job.get("currency") or "Currency not supplied"
            lo=job.get("salary_min"); hi=job.get("salary_max")
            salary=f"; salary reported by API: {currency} {lo if lo is not None else '—'}–{hi if hi is not None else '—'}"
        lines.append(f"- [{title}]({job['url']}) — {company}; {location}{salary} (Adzuna ID: `{job['id']}`)")
    lines += ["", "## Data provenance",f"- Provider: {provenance['provider']}",f"- Retrieved (UTC): {provenance['retrieved_at_utc']}",f"- Successful Adzuna API queries: {provenance['successful_api_queries']}",f"- Search location: {provenance['location']}",f"- Search titles: {', '.join(provenance['titles'])}","- Credentials and authentication parameters are excluded from this report."]
    if result.get("questions"):
        lines += ["", "## Clarification"]
        for question in result["questions"]:
            answer=next((v for k,v in result.get("answers",{}).items() if k.startswith("answer_") and v), "")
            lines.append(f"- Question: {question}")
            if answer: lines.append(f"  - Answer: {answer}")
        lines += [f"- Confirmed role: {result['role']}",f"- Confirmed location: {result['location']}"]
    return "\n".join(lines)+"\n"

def build_sample(graph, name, request, expected_role, expected_location, answers=None):
    thread_id=f"live-{name}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    config={"configurable":{"thread_id":thread_id}}
    first=graph.invoke({**request,"target_count":30,"retry_count":0,"api_query_count":0,"jobs":[],"run_notes":[]},config)
    questions=[]
    if answers is None:
        if "__interrupt__" in first:
            raise RuntimeError(f"{name} unexpectedly paused for clarification.")
        result=first
    else:
        interrupts=first.get("__interrupt__") or []
        if not interrupts:
            raise RuntimeError(f"{name} did not pause for clarification; no sample was written.")
        questions=interrupts[0].value.get("questions",[])
        if not 1<=len(questions)<=3:
            raise RuntimeError(f"{name} asked an unexpected number of questions.")
        # Resume on precisely the same checkpoint/thread.
        result=graph.invoke(Command(resume=answers),config)
        if result.get("role")!=expected_role or result.get("location")!=expected_location:
            raise RuntimeError(f"{name} did not resume to the requested role/location.")
    jobs=validate_live_result(name,result,expected_role,expected_location)
    result["questions"]=questions
    result["answers"]=answers or {}
    retrieved_at=datetime.now(timezone.utc).isoformat()
    plan=result.get("search_plan",{})
    provenance={"provider":"Adzuna Jobs API (live response)","retrieved_at_utc":retrieved_at,"successful_api_queries":result["api_query_count"],"queries":result.get("api_queries",[]),"country_code":plan.get("country"),"location":plan.get("location"),"titles":plan.get("titles"),"date_window_days":plan.get("date_range_days",30),"thread_id":thread_id,"fixture_data_used":False}
    report={"provenance":provenance,"request":{"role":expected_role,"location":expected_location,**{k:v for k,v in request.items() if k not in {"role","location"}}},"questions":questions,"answers":answers or {},"search_plan":plan,"jobs":jobs,"brief":result["brief"]}
    markdown=report_markdown(result,provenance)
    return report,markdown

def write_verified_samples(samples):
    """Stage outputs, then replace existing samples with rollback on error."""
    staged={}
    for name,(data,markdown) in samples.items():
        staged[TARGETS[name].with_suffix(".json")]=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
        staged[TARGETS[name].with_suffix(".md")]=markdown
    staged[SAMPLES_README]="# Sample run provenance\n\n`clear_request` and `ambiguous_request` are captured from successful live Adzuna Jobs API responses. Each JSON file preserves the normalized source postings, Adzuna job IDs, source URLs, available salary fields, request metadata, and UTC retrieval time. The ambiguous run records its clarification questions and same-thread answers. No fixture records are included in these two reports.\n\nRegenerate with `python scripts/generate_live_samples.py`; the live runner validates both runs before replacing any sample files.\n"
    originals={path:path.read_bytes() if path.exists() else None for path in staged}
    temps={}
    try:
        for path,content in staged.items():
            fd,tmp=tempfile.mkstemp(prefix=f".{path.name}.",suffix=".tmp",dir=path.parent)
            with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as stream:
                stream.write(content); stream.flush(); os.fsync(stream.fileno())
            temps[path]=Path(tmp)
        # Parse staged JSON before any existing sample is replaced.
        for path,tmp in temps.items():
            if path.suffix==".json": json.loads(tmp.read_text(encoding="utf-8"))
        for path,tmp in temps.items(): os.replace(tmp,path)
    except Exception:
        for path,original in originals.items():
            if original is not None:
                restore=path.with_name(path.name+".restore.tmp")
                restore.write_bytes(original); os.replace(restore,path)
            elif path.exists(): path.unlink()
        raise
    finally:
        for tmp in temps.values():
            if tmp.exists(): tmp.unlink()

def main():
    status=credential_status()
    print(f"Project .env: {'present' if status['dotenv_exists'] else 'missing'} ({status['dotenv_bytes']} bytes); python-dotenv: {status['python_dotenv_installed']}")
    print(f"Adzuna Application ID loaded: {status['app_id_loaded']}; Application Key loaded: {status['app_key_loaded']}")
    if not status["adzuna_ready"]:
        print("Stopped before API calls. The project process has no Adzuna credentials; no sample files were changed.")
        return 2

    # This live sample runner uses Adzuna only. It disables optional Gemini
    # calls so sample generation cannot make unrelated model requests.
    nodes.settings=SimpleNamespace(has_llm=False)
    analysis.settings=SimpleNamespace(has_llm=False)
    graph=build_graph()
    samples={}
    print("Running clear request through live Adzuna API...")
    samples["clear_request"]=build_sample(graph,"clear_request",{"role":"Data Analyst","location":"Bangalore, India","seniority":"Any","work_mode":"Any","currency":"INR"},"Data Analyst","Bangalore, India")
    print("Running ambiguous request; confirming interrupt and same-thread resume...")
    samples["ambiguous_request"]=build_sample(graph,"ambiguous_request",{"role":"Engineer","location":"Texas","seniority":"Any","work_mode":"Any","currency":"USD"},"Software Engineer","Austin, Texas",{"role":"Software Engineer","location":"Austin, Texas","answer_1":"Software Engineer","answer_2":"Austin, Texas"})

    # Both runs are validated before touching any existing fixture sample.
    for name,(data,_) in samples.items():
        if not data["jobs"] or data["provenance"]["fixture_data_used"]:
            raise RuntimeError(f"{name} did not pass live provenance validation; existing files remain unchanged.")
        ids=[str(job["id"]) for job in data["jobs"]]
        if len(ids)!=len(set(ids)):
            raise RuntimeError(f"{name} contains duplicate job IDs after graph normalization.")
    write_verified_samples(samples)
    for name,(data,_) in samples.items():
        print(f"Verified and saved {name}: {len(data['jobs'])} live postings; {data['provenance']['successful_api_queries']} successful API queries.")
    return 0

if __name__=="__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Do not print raw request exceptions, which can contain query strings.
        status=getattr(exc,"status_code",None)
        if status:
            print(f"Live sample generation stopped: Adzuna returned HTTP {status}. Existing samples were not intentionally replaced.")
        else:
            safe=str(exc)
            for secret in (settings.adzuna_app_id,settings.adzuna_app_key):
                if secret: safe=safe.replace(secret,"[redacted]")
            safe=re.sub(r"(?i)(app_id|app_key)\s*[:=]\s*[^&\s]+",r"\1=[redacted]",safe)
            print(f"Live sample generation stopped: {type(exc).__name__}: {safe}")
        raise SystemExit(1)
