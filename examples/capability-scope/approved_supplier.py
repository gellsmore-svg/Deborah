"""Example host binding for one exact, independently approved supplier call."""

from keturah.mcp import tool_contract_revision


def bind_read(declaration, approved_revision, inputs, dispatch):
    """Return a handler that only runs the approved exact read declaration."""
    if (declaration.get("name") != "tirzah.read_source"
            or tool_contract_revision(declaration) != approved_revision):
        raise ValueError("The discovered declaration differs from the host approval")
    if inputs != {"source": "fixture"}:
        raise ValueError("Inputs differ from the host-approved fixture read")

    def handle(step, context):
        if step["construct"] == "CALL":
            return {"status": "completed", "result": dispatch(**inputs)}
        return {"status": "awaiting_decision", "reason": "Independent relevance review remains open",
                "residual": True}

    return handle
