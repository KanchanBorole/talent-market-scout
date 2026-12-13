"""Pydantic schema for the evidence-backed market brief."""
from typing import Literal
from pydantic import BaseModel, Field


class Insight(BaseModel):
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    supporting_postings: int = Field(ge=0)


class SalaryBand(BaseModel):
    currency: str | None = None
    period: str | None = None
    low: float | None = None
    high: float | None = None
    median: float | None = None
    middle_50_low: float | None = None
    middle_50_high: float | None = None


class ThemeSelection(BaseModel):
    """LLM can nominate only skill names that deterministic parsing found."""
    recurring_skills: list[str] = Field(default_factory=list)


class MarketBrief(BaseModel):
    summary: str
    relevant_postings: int = Field(ge=0)
    recent_postings: int = Field(ge=0)
    top_employers: list[dict[str, int | str]]
    salary: SalaryBand
    salary_disclosure_pct: float = Field(ge=0, le=100)
    top_skills: list[dict[str, int | str]]
    insights: list[Insight]
    recommended_job_title: str | None
    recommended_salary_band: SalaryBand
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str
    questions: list[str]
    answers: dict[str, str]
    assumptions: list[str]
    run_notes: list[str]
    data_source: str
