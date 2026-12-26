from langgraph.graph import END, START, StateGraph

from .context_assembly import context_assembly
from .input_guardrails import input_guardrails
from .llm_generation import llm_generation
from .output_guardrails import output_guardrails
from .query_processing import query_processing
from .reranking import reranking
from .retrieval import retrieval
from .state import PipelineState


builder = StateGraph(PipelineState)
builder.add_node("input_guardrails", input_guardrails)
builder.add_node("query_processing", query_processing)
builder.add_node("retrieval", retrieval)
builder.add_node("reranking", reranking)
builder.add_node("context_assembly", context_assembly)
builder.add_node("llm_generation", llm_generation)
builder.add_node("output_guardrails", output_guardrails)

builder.add_edge(START, "input_guardrails")
builder.add_edge("input_guardrails", "query_processing")
builder.add_edge("query_processing", "retrieval")
builder.add_edge("retrieval", "reranking")
builder.add_edge("reranking", "context_assembly")
builder.add_edge("context_assembly", "llm_generation")
builder.add_edge("llm_generation", "output_guardrails")
builder.add_edge("output_guardrails", END)

graph = builder.compile()
