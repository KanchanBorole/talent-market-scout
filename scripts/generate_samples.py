"""Generate reproducible sample runs using synthetic test data, never live jobs."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import nodes
from graph import build_graph
from langgraph.types import Command

FIXTURE=[
 {"id":"fixture-1","title":"Data Analyst","company":"Fixture Analytics Co","location":"Bangalore, India","description":"SQL Python Tableau PostgreSQL Excel Power BI","url":"https://example.invalid/jobs/fixture-1","created":"2026-12-01T10:00:00Z","salary_min":800000,"salary_max":1200000,"salary_period":"year","currency":"INR"},
 {"id":"fixture-2","title":"Business Data Analyst","company":"Fixture Market Labs","location":"Bangalore, India","description":"SQL Python Power BI communication","url":"https://example.invalid/jobs/fixture-2","created":"2026-12-04T10:00:00Z","salary_min":900000,"salary_max":1300000,"salary_period":"annual","currency":"INR"},
 {"id":"fixture-2","title":"Business Data Analyst","company":"Fixture Market Labs","location":"Bangalore, India","description":"SQL Python Power BI communication","url":"https://example.invalid/jobs/fixture-2","created":"2026-12-04T10:00:00Z","salary_min":900000,"salary_max":1300000,"salary_period":"annual","currency":"INR"},
]

def fetch(*args,**kwargs): return FIXTURE
class FakeTool:
    @staticmethod
    def invoke(args): return fetch(**args)
original_fetch_jobs=nodes.fetch_jobs
def marked_fetch(state):
    result=original_fetch_jobs(state); result["data_source"]="TEST FIXTURE ONLY — synthetic postings; not live Adzuna data"
    result["run_notes"] += ["Sample generated from synthetic test fixtures; no real API postings were fetched."]
    return result
nodes.adzuna_jobs_search=FakeTool; nodes.fetch_jobs=marked_fetch
graph=build_graph(); cfg={"configurable":{"thread_id":"sample-clear-2026-12-12"}}
clear=graph.invoke({"role":"Data Analyst","location":"Bangalore, India","seniority":"Any","work_mode":"Any","currency":"INR","target_count":1,"jobs":[],"run_notes":[]},cfg)

cfg2={"configurable":{"thread_id":"sample-ambiguous-2026-12-12"}}
first=graph.invoke({"role":"Engineer","location":"Texas","seniority":"Any","work_mode":"Any","currency":"USD","target_count":1,"jobs":[],"run_notes":[]},cfg2)
questions=first["__interrupt__"][0].value["questions"]
answers={"role":"Software Engineer","location":"Austin, Texas","answer_1":"Software engineering","answer_2":"Austin, Texas"}
ambiguous=graph.invoke(Command(resume=answers),cfg2)

for name,result,qs,ans,thread_id in [("clear_request",clear,[],{},"sample-clear-2026-12-12"),("ambiguous_request",ambiguous,questions,answers,"sample-ambiguous-2026-12-12")]:
    result["brief"]["questions"]=qs; result["brief"]["answers"]=ans
    result["brief"]["data_source"]="TEST FIXTURE ONLY — synthetic postings; not live Adzuna data"
    result["brief"]["run_notes"].append("Synthetic fixture output; do not present as live market evidence.")
    result["markdown"]=__import__('analysis').to_markdown(result["brief"])
    (ROOT/"samples"/f"{name}.json").write_text(json.dumps({"provenance":"TEST FIXTURE ONLY — synthetic postings, not live Adzuna results","thread_id":thread_id,"resumed_thread_id":thread_id if qs else None,"request":{"role":result["role"],"location":result["location"]},"questions":qs,"answers":ans,"search_plan":result["search_plan"],"jobs":result["jobs"],"brief":result["brief"],"markdown":result["markdown"]},indent=2),encoding="utf-8")
    (ROOT/"samples"/f"{name}.md").write_text("<!-- TEST FIXTURE ONLY — synthetic postings; not live Adzuna results. -->\n\n"+result["markdown"],encoding="utf-8")
print("Generated both sample scenarios using fixtures.")
print("Clear:",clear["brief"]["relevant_postings"],"jobs; clarification interrupt:",bool(first.get("__interrupt__")))
print("Ambiguous resumed:",ambiguous["role"],"in",ambiguous["location"],"on the same thread;",ambiguous["brief"]["relevant_postings"],"jobs")
