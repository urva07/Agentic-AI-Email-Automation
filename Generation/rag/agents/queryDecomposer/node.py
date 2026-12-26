from rag.llms import getLLM

from .prompts import decomposition_prompt


llm = getLLM("query_decomposer")

def chatbot_node(state):
    incoming_email = state["messages"][-1].content
    messages = decomposition_prompt.format_messages(incoming_email=incoming_email)
    response = llm.invoke(messages)

    return {
        "messages": [response]
    }
