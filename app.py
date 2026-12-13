"""Streamlit UI for the Talent Market Scout graph."""
import json, uuid
import streamlit as st
from graph import scout_graph
from langgraph.types import Command
from config import credential_status

st.set_page_config(page_title="Talent Market Scout",page_icon="🧭",layout="wide")
st.title("🧭 Talent Market Scout")
st.caption("Evidence-backed hiring market briefs from real Adzuna job postings.")
status=credential_status()
st.caption(f"Adzuna credentials: Application ID {'loaded' if status['app_id_loaded'] else 'missing'}; Application Key {'loaded' if status['app_key_loaded'] else 'missing'}. .env at {status['dotenv_path']} ({status['dotenv_bytes']} bytes).")

if "thread_id" not in st.session_state: st.session_state.thread_id=str(uuid.uuid4())
if "pending" not in st.session_state: st.session_state.pending=False
if "result" not in st.session_state: st.session_state.result=None

with st.form("request"):
    left,right=st.columns(2)
    role=left.text_input("Job role",placeholder="Data Analyst")
    location=right.text_input("Location",placeholder="Bangalore, India")
    seniority=left.selectbox("Seniority",["Any","Entry level","Mid level","Senior","Lead"])
    mode=right.selectbox("Work mode",["Any","On-site","Hybrid","Remote"])
    currency=left.selectbox("Currency",["INR","USD","GBP","EUR","CAD","AUD"])
    submitted=st.form_submit_button("Scout the market",type="primary")

def config(): return {"configurable":{"thread_id":st.session_state.thread_id}}

if submitted:
    if not role or not location: st.error("Enter both a job role and location.")
    else:
        st.session_state.thread_id=str(uuid.uuid4()); st.session_state.pending=False; st.session_state.result=None
        try:
            with st.spinner("Checking request and preparing the search…"):
                out=scout_graph.invoke({"role":role,"location":location,"seniority":seniority,"work_mode":mode,"currency":currency,"target_count":30,"retry_count":0,"jobs":[],"run_notes":[]},config())
            if "__interrupt__" in out:
                st.session_state.pending=True
                st.session_state.questions=out["__interrupt__"][0].value.get("questions",[])
                st.info("A couple of details will help us search accurately.")
            else: st.session_state.result=out
        except Exception as exc: st.error(f"The scouting run could not finish: {exc}")

if st.session_state.pending:
    st.subheader("A few clarifications")
    answers={}
    with st.form("clarification"):
        for i,q in enumerate(st.session_state.questions): answers[f"answer_{i+1}"]=st.text_input(q,key=f"answer_{i+1}")
        # Explicit fields let the user override inferred values.
        corrected_role=st.text_input("Confirmed role",value=role if 'role' in locals() else "Engineer")
        corrected_location=st.text_input("Confirmed location",value=location if 'location' in locals() else "Texas")
        resume=st.form_submit_button("Continue with these answers",type="primary")
    if resume:
        answers.update({"role":corrected_role,"location":corrected_location})
        try:
            with st.spinner("Resuming the same scouting run…"):
                out=scout_graph.invoke(Command(resume=answers),config())
            st.session_state.pending=False; st.session_state.result=out
        except Exception as exc: st.error(f"Could not resume the run: {exc}")

out=st.session_state.result
if out:
    st.subheader("Search plan")
    st.json(out.get("search_plan",{}))
    st.write(f"Collected **{len(out.get('jobs',[]))}** unique job postings. Source: {out.get('data_source','Adzuna')}.")
    if out.get("error"):
        prefix=f"HTTP {out['api_status']}: " if out.get("api_status") else ""
        st.warning(prefix+out["error"])
    brief=out.get("brief",{})
    if brief:
        col1,col2,col3=st.columns(3)
        col1.metric("Relevant postings",brief.get("relevant_postings",0)); col2.metric("Recent (30 days)",brief.get("recent_postings",0)); col3.metric("Salary disclosed",f"{brief.get('salary_disclosure_pct',0)}%")
        st.subheader("Hiring outlook"); st.markdown(f"**{brief.get('hiring_outlook')}** — {brief.get('outlook_reason')}")
        st.subheader("Salary analysis"); st.json(brief.get("salary",{}))
        st.subheader("Most requested skills")
        skills=brief.get("top_skills",[])
        if skills: st.bar_chart({x["name"]:x["count"] for x in skills})
        st.subheader("Evidence and confidence")
        for insight in brief.get("insights",[]): st.markdown(f"**{insight['confidence']} confidence** ({insight['supporting_postings']} postings) — {insight['finding']}")
        st.subheader("Job postings")
        for job in out.get("jobs",[]):
            title=job.get("title") or "Untitled posting"; company=job.get("company") or "Employer not listed"
            if job.get("url"): st.markdown(f"- [{title}]({job['url']}) — {company} · {job.get('location','')}")
            else: st.markdown(f"- {title} — {company} · {job.get('location','')}")
        st.download_button("Download JSON",json.dumps(brief,indent=2),"talent_market_brief.json","application/json")
        st.download_button("Download Markdown",out.get("markdown",""),"talent_market_brief.md","text/markdown")
        with st.expander("Run notes and assumptions"):
            st.write(brief.get("run_notes",[])); st.write(brief.get("assumptions",[]))
    else: st.warning("The graph ended without a report. Check credentials and run notes.")

st.caption("Requires Adzuna credentials for real postings. Set ADZUNA_APP_ID and ADZUNA_APP_KEY in Streamlit secrets or a local .env file. LLM clarification and title suggestions are optional; deterministic fallbacks keep the workflow usable without an LLM key.")
