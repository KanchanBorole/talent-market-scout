from nodes import intake, route_clarification

def test_clear_request_skips_pause():
    state=intake({"role":"Data Analyst","location":"Bangalore, India"})
    assert state["needs_clarification"] is False
    assert route_clarification(state)=="plan"

def test_engineer_texas_asks_targeted_questions():
    state=intake({"role":"Engineer","location":"Texas"})
    assert state["needs_clarification"] is True
    assert 1 <= len(state["questions"]) <= 3
    assert route_clarification(state)=="clarify"
