<<<<<<< HEAD
# Talent Market Scout

A human-in-the-loop hiring market research agent. It turns a role and location into an evidence-backed brief using public job postings from Adzuna.

> **Data integrity:** Live postings require Adzuna credentials. Without them, tests use synthetic fixtures marked as fixtures. Fixture output is not market evidence. Never cite it as real jobs.

## Features

- LangGraph `StateGraph`, typed `ScoutState`, conditional clarification and retry routing.
- `interrupt()` / `Command(resume=...)` on the same `MemorySaver` thread.
- Adzuna retrieval wrapped in a LangChain tool; Gemini can suggest titles, phrase clarification, and review posting batches for recurring skills.
- Deduplication, preserved source URLs, bounded search broadening, salary normalization and skill alias merging.
- Pydantic report with JSON and Markdown downloads, source links and confidence-tagged findings.
- Streamlit interface, local `.env` and hosted Streamlit secrets support.

Confidence is deliberately sample-size based: demand is High at 30+ postings, Medium at 10–29, and Low below 10. The salary disclosure insight is High only with at least 30 total postings; recent-posting insight is Medium with at least 10 and Low below that.

Gemini analysis runs only when `GOOGLE_API_KEY` is configured and sends posting excerpts to the selected model; provider usage could count toward your account quota. No API calls or charges were made while creating this project.

## Architecture

```mermaid
flowchart LR
  A[Request intake] --> B{Needs clarification?}
  B -- Yes --> C[interrupt: ask user]
  C --> D[Resume same thread]
  D --> E[Plan search]
  B -- No --> E
  E --> F[Adzuna tool fetch and dedupe]
  F --> G{Enough postings or 2 retries?}
  G -- No --> H[Broaden query]
  H --> F
  G -- Yes --> I[Analyze and validate Pydantic brief]
  I --> J[JSON and Markdown]
```

## Stack

Python 3.11+, LangGraph, LangChain, Pydantic, Adzuna API, optional Google Gemini, Streamlit.

## Setup

Open a terminal in the project folder. In PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If `py -3.11` is unavailable, install Python 3.11 from python.org and reopen PowerShell. Put keys in `.env` (never commit it): `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`; optionally `GOOGLE_API_KEY` and `GEMINI_MODEL`. Obtain Adzuna keys from the Adzuna developer/API registration portal and a Gemini key from Google AI Studio. The agent still works without Gemini, but live fetch requires Adzuna credentials.

The app loads `.env` from the project root next to `config.py`, regardless of the terminal's current directory. Verify loaded-key presence without displaying values with `python scripts/check_adzuna_connection.py`; this makes one live request only when both keys are loaded.

## Run

```powershell
streamlit run app.py
```

Open the local URL printed in the terminal. Try **Data Analyst / Bangalore, India** for the direct path, then **Engineer / Texas** to see clarification and same-thread resume. The latter asks the user to choose a discipline and a city; then the app fetches postings and renders the brief. With credentials absent, the app reports the API error and produces an empty, honest brief.

## Tests

```powershell
pytest -q
```

Tests mock the API with clearly labelled fixtures and exercise analysis, dedupe, API failure, interrupt, and resume. They do not claim a live API run. See `samples/` for fixture provenance and captured outputs.

## Samples

`samples/clear_request.*` and `samples/ambiguous_request.*` capture graph outputs from unit-test fixtures only when live credentials are unavailable; read provenance notes in each artifact. Sources deliberately use `example.invalid`. To produce live samples, configure keys and run the UI or CLI workflow; replace fixture outputs only with real returned data.

## Deployment

See [docs/deployment_guide.md](docs/deployment_guide.md). Streamlit Community Cloud uses `app.py` and `requirements.txt`; add API keys in app Secrets as TOML. Do not deploy publicly without reviewing the repository and approving publication.

## Limitations

Adzuna results depend on its coverage, query behavior and rate limits. Skill detection uses transparent keyword matching. Salary periods rely on the source API's salary fields and are reported only for comparable values in a common currency; unreported or unknown values are excluded. Hiring outlook is a simple directional heuristic, especially weak for small samples. The app does not purchase services or publish/deploy on your behalf.

## Assessment materials

See `docs/requirement_checklist.md`, `docs/technical_writeup.md` and `docs/demo_script.md`. Do not add the confidential assessment PDF to GitHub.
=======
# talent-market-scout
>>>>>>> caa24d8297c2bb53e83911b86556217ae8603af2
