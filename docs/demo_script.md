# 2–3 minute demo script

**Intro (15 sec):** “Hi, this is Talent Market Scout. It takes a role and location, checks real Adzuna job postings, and turns them into a short evidence-based market brief.”

**Architecture (30 sec):** “The workflow is a LangGraph StateGraph. Its typed state carries the request and results. We can see the intake, clarification, plan, fetch, retry and analysis nodes. The jobs API is exposed as a LangChain tool, and Pydantic checks the final report structure.”

**Clear request (35 sec):** “I’ll enter Data Analyst and Bangalore, India. This is specific enough, so the graph skips the human pause and goes straight to its search plan. It fetches postings, removes duplicates and keeps each source link. The counts and salary statistics come from the returned postings.”

**Ambiguous request (40 sec):** “Now I’ll try Engineer and Texas. Engineer could mean several disciplines, and Texas covers a large area, so the graph pauses with targeted questions. I’ll answer software engineering and Austin. Streamlit resumes the same graph thread using Command resume, so it continues from the pause instead of starting over.”

**Report (25 sec):** “Here are posting volume, recent jobs, employers, salary disclosure, skills, confidence tags and the hiring outlook. I can open the original posting links or download JSON and Markdown. If the API has no salary data, the report says that instead of guessing.”

**Close (10 sec):** “The main design choice is keeping the data calculations traceable and making the clarification and retry decisions explicit in the graph.”
