from rag.llms import getLLM

from .prompts import mail_generation_prompt
from .state import GeneratedMail


llm = getLLM("mail_generation").with_structured_output(GeneratedMail)


def mail_generation_node(state):
    """Draft a structured reply from the incoming email and retrieved context."""
    incoming_email = state.get("incoming_email")
    if not isinstance(incoming_email, str) or not incoming_email.strip():
        raise ValueError("incoming_email must be a non-empty string")

    context = state.get("context", "")
    if not isinstance(context, str):
        raise TypeError("context must be a string")

    messages = mail_generation_prompt.format_messages(
        incoming_email=incoming_email.strip(),
        context=context.strip() or "No supporting context was retrieved.",
    )
    generated_mail = llm.invoke(messages)
    return {"mail": generated_mail.model_dump()}
