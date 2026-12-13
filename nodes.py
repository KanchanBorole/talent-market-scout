"""LangGraph node functions."""
import json, re
from langgraph.types import interrupt
from config import settings
from prompts import CLARIFY_PROMPT, TITLE_PROMPT
from tools import adzuna_jobs_search, AdzunaAPIError, MissingAdzunaCredentials
import requests

def _llm():
    if not settings.has_llm: return None
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=settings.gemini_model,google_api_key=settings.google_api_key,temperature=0)

def _array(text):
    try: return json.loads(text)
    except Exception:
        found=re.search(r"\[[\s\S]*\]",str(text))
        if found:
            try: return json.loads(found.group())
            except Exception: pass
    return []

def intake(state):
    role=(state.get("role") or "").strip(); location=(state.get("location") or "").strip()
    vague_role=role.lower() in {"engineer","developer","analyst","manager","designer","specialist","worker","professional",""}
    vague_location=location.lower() in {"texas","california","new york","usa","united states","india","europe",""}
    questions=[]
    if vague_role: questions.append("What type of Engineer do you mean (software, civil, mechanical, or another discipline)?" if role.lower()=="engineer" else "What specific job function or discipline should we search for?")
    if vague_location: questions.append("Which city or metro area in Texas should we focus on?" if location.lower()=="texas" else "Which city or metro area should we focus on?")
    llm=_llm()
    if llm and questions:
        try:
            proposed=_array(llm.invoke(CLARIFY_PROMPT.format(role=role,location=location,seniority=state.get("seniority","Any"),work_mode=state.get("work_mode","Any"))).content)
            if proposed: questions=[str(q) for q in proposed[:3]]
        except Exception: pass
    if state.get("answers"):
        answers=state["answers"]
        return {"role":answers.get("role",role),"location":answers.get("location",location),"questions":state.get("questions",questions),"needs_clarification":False,"run_notes":[f"Clarification answers recorded: {answers}"]}
    return {"questions":questions,"needs_clarification":bool(questions)}

def clarification(state):
    answers=interrupt({"questions":state.get("questions",[]),"message":"Please answer these questions. Include role and location fields if you prefer."})
    answers=answers if isinstance(answers,dict) else {str(i):str(x) for i,x in enumerate(answers if isinstance(answers,list) else [answers])}
    role=answers.get("role",state.get("role","Engineer")); location=answers.get("location",state.get("location","Texas"))
    text=" ".join(str(x) for x in answers.values())
    if not answers.get("role"):
        discipline=next((w for w in ["software","civil","mechanical","electrical","data","structural"] if w in text.lower()),None)
        if discipline and role.lower()=="engineer": role=discipline.title()+" Engineer"
    if not answers.get("location"):
        city=re.search(r"\b(Austin|Dallas|Houston|San Antonio|Fort Worth|El Paso|Plano)\b",text,re.I)
        if city: location=f"{city.group(0)}, Texas"
    merged={**state.get("answers",{}),**{str(k):str(v) for k,v in answers.items()}}
    note=f"Clarification answers recorded: {merged}"
    if role.strip().lower()=="engineer" or location.strip().lower()=="texas":
        note += " Answers remained broad; proceeded with the original scope and recorded this as an assumption."
    return {"role":role,"location":location,"answers":merged,"needs_clarification":False,"run_notes":[note]}

def route_clarification(state): return "clarify" if state.get("needs_clarification") else "plan"

def plan_search(state):
    role=state.get("role",""); titles=[role]
    llm=_llm()
    if llm:
        try:
            response=llm.bind_tools([adzuna_jobs_search]).invoke(TITLE_PROMPT.format(role=role,location=state.get("location","")))
            titles += [str(t) for t in _array(response.content) if t]
        except Exception: pass
    defaults={"data analyst":["Business Data Analyst","Reporting Analyst","BI Analyst"],"software engineer":["Software Developer","Application Developer"],"data engineer":["ETL Developer","Analytics Engineer"],"product manager":["Product Owner","Technical Product Manager"]}
    titles += defaults.get(role.lower(),[])
    titles=list(dict.fromkeys(titles))[:4]
    loc=state.get("location","").lower()
    country="in" if any(x in loc for x in ["india","bangalore","bengaluru"]) else "us" if any(x in loc for x in ["texas","usa","united states"]) else "gb"
    plan={"titles":titles,"location":state.get("location"),"country":country,"date_range_days":30,"target_postings":state.get("target_count",30),"max_broadening_retries":2}
    return {"search_plan":plan,"retry_count":0,"run_notes":state.get("run_notes",[])+["Search planned for the last 30 days; Adzuna results are sorted newest first."]}

def fetch_jobs(state):
    plan=state["search_plan"]; jobs=[]; errors=[]; api_status=None; successful_queries=[]
    for title in plan["titles"]:
        try:
            jobs.extend(adzuna_jobs_search.invoke({"role":title,"location":plan["location"],"country":plan["country"],"page":1}))
            successful_queries.append({"role":title,"location":plan["location"],"country_code":plan["country"],"page":1,"max_days_old":30,"results_per_page":50})
        except Exception as exc:
            if isinstance(exc,MissingAdzunaCredentials):
                detail="Adzuna credentials are missing from the running process. Check the project-root .env and restart Streamlit."
            elif isinstance(exc,AdzunaAPIError):
                api_status=exc.status_code
                detail=f"Adzuna API returned HTTP {api_status}: {exc}"
            elif isinstance(exc,requests.Timeout): detail="Adzuna request timed out (no HTTP status received)."
            elif isinstance(exc,requests.ConnectionError): detail="Could not connect to Adzuna (no HTTP status received); check network access."
            elif isinstance(exc,requests.RequestException): detail=f"Adzuna HTTP client error ({type(exc).__name__}); no API key or request URL was logged."
            else: detail=f"Adzuna request failed ({type(exc).__name__}); no API key or request URL was logged."
            errors.append(detail); break
    seen=set(); unique=[]
    for job in jobs:
        key=job.get("id") or job.get("url") or f"{job.get('title')}|{job.get('company')}|{job.get('location')}".lower()
        if key not in seen: seen.add(key); unique.append(job)
    note=state.get("run_notes",[])+[f"Fetched {len(unique)} unique postings from Adzuna."]
    if errors: note.append("API issue: "+"; ".join(errors))
    all_queries=state.get("api_queries",[])+successful_queries
    return {"jobs":unique,"run_notes":note,"error":"; ".join(errors) if errors else "","api_status":api_status,"api_query_count":len(all_queries),"api_queries":all_queries,"data_source":"Adzuna"}

def route_enough(state):
    return "analyze" if len(state.get("jobs",[]))>=state.get("target_count",30) or state.get("retry_count",0)>=2 else "broaden"

def broaden(state):
    p=dict(state["search_plan"])
    p["titles"]=list(dict.fromkeys(p["titles"]+[state.get("role","")+" jobs"]))
    return {"search_plan":p,"retry_count":state.get("retry_count",0)+1,"run_notes":state.get("run_notes",[])+[f"Broadened search, retry {state.get('retry_count',0)+1}/2."]}

def analyze_jobs(state):
    from analysis import analyze, to_markdown
    brief=analyze(state.get("jobs",[]),state,state.get("questions"),state.get("answers"),state.get("run_notes"),state.get("data_source","Adzuna"))
    return {"brief":brief.model_dump(),"markdown":to_markdown(brief)}
