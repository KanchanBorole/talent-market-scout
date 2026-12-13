"""Typed state shared by all graph nodes."""
from typing import Any, TypedDict


class ScoutState(TypedDict, total=False):
    role: str
    location: str
    seniority: str
    work_mode: str
    currency: str
    answers: dict[str, str]
    questions: list[str]
    needs_clarification: bool
    search_plan: dict[str, Any]
    jobs: list[dict[str, Any]]
    retry_count: int
    target_count: int
    run_notes: list[str]
    brief: dict[str, Any]
    markdown: str
    error: str
    api_status: int | None
    api_query_count: int
    api_queries: list[dict[str, str | int]]
    data_source: str
