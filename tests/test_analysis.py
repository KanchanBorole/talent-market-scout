from analysis import analyze, to_markdown

def test_salary_normalization_and_missing_values():
    jobs=[{"title":"Analyst","description":"Postgres SQL","salary_min":12,"salary_max":18,"salary_period":"hourly","currency":"USD"},{"title":"Analyst","description":"PostgreSQL Python","salary_min":100000,"salary_max":120000,"salary_period":"year","currency":"USD"},{"title":"Analyst","description":"SQL","salary_min":None,"salary_max":None}]
    brief=analyze(jobs,{"role":"Analyst","location":"Austin"})
    assert brief.salary.median is not None
    assert brief.salary.middle_50_low <= brief.salary.middle_50_high
    assert brief.salary_disclosure_pct == 66.7
    skills={s["name"]:s["count"] for s in brief.top_skills}
    assert skills["PostgreSQL"] == 2
    assert "# Talent Market Scout" in to_markdown(brief)

def test_empty_sample_has_no_invented_salary():
    brief=analyze([],{"role":"Analyst","location":"Nowhere"})
    assert brief.relevant_postings == 0
    assert brief.salary.median is None
    assert brief.salary_disclosure_pct == 0

def test_analysis_accepts_more_than_200_records():
    jobs=[{"id":str(i),"title":"Analyst","company":"Employer","description":"SQL Python"} for i in range(205)]
    brief=analyze(jobs,{"role":"Analyst","location":"Test location"})
    assert brief.relevant_postings==205
    assert {item["name"]:item["count"] for item in brief.top_skills}["SQL"]==205
