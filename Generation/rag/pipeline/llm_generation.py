from typing import Any

from ..agents.mailGeneration.node import mail_generation_node
from utils.logger import logger
from .state import PipelineState


def llm_generation(state: PipelineState) -> dict[str, Any]:
    """Generate a structured email reply from the incoming email and context."""
    incoming_email = state.get("incoming_email")
    if not isinstance(incoming_email, str) or not incoming_email.strip():
        logger.warning("pipeline.llm_generation.invalid_incoming_email")
        raise ValueError("incoming_email must be a non-empty string")

    context = state.get("context", "")
    if not isinstance(context, str):
        logger.warning("pipeline.llm_generation.invalid_context")
        raise TypeError("context must be a string")

    normalized_email = incoming_email.strip()
    logger.info(
        "pipeline.llm_generation.started",
        incoming_email=normalized_email,
        context=context,
    )

    try:
        result = mail_generation_node(
            {
                "incoming_email": normalized_email,
                "context": context,
            }
        )
    except Exception:
        logger.exception(
            "pipeline.llm_generation.failed",
            incoming_email=normalized_email,
            context=context,
        )
        raise

    if not isinstance(result, dict):
        logger.warning("pipeline.llm_generation.invalid_result", result=result)
        raise TypeError("Mail generation agent must return a result object")

    mail = result.get("mail")
    if not isinstance(mail, dict):
        logger.warning("pipeline.llm_generation.invalid_mail_structure", result=result)
        raise TypeError("Mail generation agent must return a structured mail")

    subject = mail.get("subject")
    body = mail.get("body")
    if not isinstance(subject, str) or not subject.strip():
        logger.warning("pipeline.llm_generation.invalid_subject", mail=mail)
        raise ValueError("Generated mail must include a non-empty subject")
    if not isinstance(body, str) or not body.strip():
        logger.warning("pipeline.llm_generation.invalid_body", mail=mail)
        raise ValueError("Generated mail must include a non-empty body")

    generated_mail = {"subject": subject.strip(), "body": body.strip()}
    logger.info(
        "pipeline.llm_generation.completed",
        generated_mail=generated_mail,
    )
    return {"generated_mail": generated_mail}
