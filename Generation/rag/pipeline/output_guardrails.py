from .state import PipelineState


def output_guardrails(state: PipelineState) -> dict[str, dict[str, str]]:
    """Validate and normalize the generated email fields."""
    mail = state.get("generated_mail")
    if not isinstance(mail, dict):
        raise ValueError("Generated mail must be present as a structured object")

    subject = mail.get("subject")
    body = mail.get("body")
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("Generated mail must have a non-empty subject")
    if not isinstance(body, str) or not body.strip():
        raise ValueError("Generated mail must have a non-empty body")

    return {"generated_mail": {"subject": subject.strip(), "body": body.strip()}}
