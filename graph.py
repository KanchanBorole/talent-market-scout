"""StateGraph with both conditional decisions and resumable clarification."""
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from state import ScoutState
from nodes import intake, clarification, route_clarification, plan_search, fetch_jobs, route_enough, broaden, analyze_jobs

def build_graph(checkpointer=None):
    graph=StateGraph(ScoutState)
    graph.add_node("intake",intake); graph.add_node("clarify",clarification); graph.add_node("plan",plan_search); graph.add_node("fetch",fetch_jobs); graph.add_node("broaden",broaden); graph.add_node("analyze",analyze_jobs)
    graph.add_edge(START,"intake")
    graph.add_conditional_edges("intake",route_clarification,{"clarify":"clarify","plan":"plan"})
    graph.add_edge("clarify","plan"); graph.add_edge("plan","fetch")
    graph.add_conditional_edges("fetch",route_enough,{"broaden":"broaden","analyze":"analyze"})
    graph.add_edge("broaden","fetch"); graph.add_edge("analyze",END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())

scout_graph=build_graph()
