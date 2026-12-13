from langgraph.types import Command
import nodes
from graph import build_graph

FIXTURE=[{"id":"A","title":"Data Analyst","company":"Example Co","location":"Bangalore","description":"SQL Python Tableau PostgreSQL","url":"https://example.invalid/job/A","created":"2026-12-01T00:00:00Z","salary_min":800000,"salary_max":1200000,"salary_period":"year","currency":"INR"},{"id":"A","title":"Data Analyst","company":"Example Co","location":"Bangalore","description":"SQL Python PostgreSQL","url":"https://example.invalid/job/A","created":"2026-12-01T00:00:00Z","salary_min":800000,"salary_max":1200000,"salary_period":"year","currency":"INR"}]

def fake_fetch(*args,**kwargs): return FIXTURE
class FakeTool:
    @staticmethod
    def invoke(args): return fake_fetch(**args)

def test_clear_request_graph_and_dedup(monkeypatch):
    monkeypatch.setattr(nodes,"adzuna_jobs_search",FakeTool)
    graph=build_graph()
    result=graph.invoke({"role":"Data Analyst","location":"Bangalore, India","target_count":1,"jobs":[],"run_notes":[]},{"configurable":{"thread_id":"test-clear"}})
    assert len(result["jobs"])==1
    assert result["brief"]["relevant_postings"]==1
    assert result["markdown"] and result["brief"]["data_source"]=="Adzuna"

def test_interrupt_resume_same_thread(monkeypatch):
    monkeypatch.setattr(nodes,"adzuna_jobs_search",FakeTool)
    graph=build_graph(); config={"configurable":{"thread_id":"same-thread"}}
    first=graph.invoke({"role":"Engineer","location":"Texas","target_count":1,"jobs":[],"run_notes":[]},config)
    assert first.get("__interrupt__")
    resumed=graph.invoke(Command(resume={"role":"Software Engineer","location":"Austin, Texas","answer_1":"Software","answer_2":"Austin"}),config)
    assert resumed["role"]=="Software Engineer"
    assert resumed["brief"]["relevant_postings"]==1

def test_api_missing_credentials_is_handled(monkeypatch):
    from tools import MissingAdzunaCredentials
    class BrokenTool:
        @staticmethod
        def invoke(args): raise MissingAdzunaCredentials("credentials unavailable")
    monkeypatch.setattr(nodes,"adzuna_jobs_search",BrokenTool)
    result=build_graph().invoke({"role":"Data Analyst","location":"Bangalore","target_count":1,"jobs":[],"run_notes":[]},{"configurable":{"thread_id":"api-error"}})
    assert result["jobs"]==[]
    assert "credentials are missing from the running process" in result["error"]

def test_search_broadens_at_most_twice(monkeypatch):
    class EmptyTool:
        calls=0
        @classmethod
        def invoke(cls,args): cls.calls+=1; return []
    monkeypatch.setattr(nodes,"adzuna_jobs_search",EmptyTool)
    result=build_graph().invoke({"role":"Data Analyst","location":"Bangalore","target_count":30,"jobs":[],"run_notes":[]},{"configurable":{"thread_id":"retry-limit"}})
    assert result["retry_count"]==2
    assert sum("Broadened search" in note for note in result["brief"]["run_notes"])==2
    assert result["jobs"]==[]
    assert EmptyTool.calls <= 14
