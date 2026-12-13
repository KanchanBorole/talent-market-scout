# Assessment checklist

Checklist transcribed from the five-page confidential assessment; the PDF is deliberately not copied into this repository.

- [x] Explicit LangGraph StateGraph and typed state.
- [x] Ambiguity detection with 1–3 questions, `interrupt()`, `Command(resume=...)`, `MemorySaver`, and same-thread config.
- [x] Clear requests skip interruption.
- [x] Search titles, location, date guidance and target count.
- [x] Adzuna API exposed as a LangChain `@tool`, bound to the model when available; normalized results and deduplication.
- [x] Broaden and retry at most twice before analysis.
- [x] Deterministic demand, recency, employers, comparable salary statistics and per-posting skill counts; alias merge.
- [x] Pydantic brief, JSON and Markdown.
- [x] Streamlit pause/resume UI and source links.
- [x] Clear error and small-sample behavior.
- [x] Two sample run artifacts, explicitly marked as fixtures if credentials are unavailable.
- [x] README, one-page technical note, demo script and deployment notes.
- [ ] Live Adzuna sample runs: require user's API credentials and network availability.
- [ ] Public GitHub push, public deployment and demo recording: intentionally left to the user.
