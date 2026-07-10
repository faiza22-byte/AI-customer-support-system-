"""
Multi-agent LangGraph pipeline:

  retrieval_agent
       ↓
  generation_agent
       ↓
  evaluation_agent   ← hallucination + quality + retrieval scoring
       ↓
  Manager Agent (route_after_evaluation)
       ↓              ↓
  auto_send_agent  escalation_agent
"""
from langgraph.graph import StateGraph, END
from app.agents.state import TicketState
from app.agents.nodes import (
    retrieval_agent,
    generation_agent,
    evaluation_agent,
    route_after_evaluation,
    auto_send_agent,
    escalation_agent
)

def build_graph():
    graph = StateGraph(TicketState)

    graph.add_node("retrieval_agent", retrieval_agent)
    graph.add_node("generation_agent", generation_agent)
    graph.add_node("evaluation_agent", evaluation_agent)
    graph.add_node("auto_send_agent", auto_send_agent)
    graph.add_node("escalation_agent", escalation_agent)

    graph.set_entry_point("retrieval_agent")
    graph.add_edge("retrieval_agent", "generation_agent")
    graph.add_edge("generation_agent", "evaluation_agent")

    # Manager Agent decides routing after evaluation
    graph.add_conditional_edges(
        "evaluation_agent",
        route_after_evaluation,
        {
            "auto_send": "auto_send_agent",
            "escalate": "escalation_agent"
        }
    )

    graph.add_edge("auto_send_agent", END)
    graph.add_edge("escalation_agent", END)

    return graph.compile()

support_agent = build_graph()
