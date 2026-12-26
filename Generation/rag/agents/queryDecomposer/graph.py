from langgraph.graph import END, START, StateGraph

from .node import chatbot_node
from .state import QueryDecomposerState


builder = StateGraph(QueryDecomposerState)
builder.add_node("decompose_query", chatbot_node)
builder.add_edge(START, "decompose_query")
builder.add_edge("decompose_query", END)

graph = builder.compile()