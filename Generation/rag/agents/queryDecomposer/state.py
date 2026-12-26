from typing import Annotated
from typing_extensions import TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class QueryDecomposerState(TypedDict):
    """Conversation state for query decomposition."""

    messages: Annotated[list[AnyMessage], add_messages]