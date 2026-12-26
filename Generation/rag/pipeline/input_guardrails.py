from .state import PipelineState


def input_guardrails(state: PipelineState) -> dict[str, str]:
    """Validate and normalize the incoming email text."""
    incoming_email = state.get("incoming_email", "")
    if not isinstance(incoming_email, str) or not incoming_email.strip():
        raise ValueError("incoming_email must be a non-empty string")
    return {"incoming_email": incoming_email.strip()}
