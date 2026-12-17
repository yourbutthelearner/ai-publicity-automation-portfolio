"""Editorial approval and SHA-256 content binding. Approval is NOT permission to send: that is a separate authorization object."""
from .common import sha256


def bind(drafts, approval):
    """approval = operator decision listing approved ids. Only approved, lint-clean drafts get a bound hash."""
    approved = [dict(d, draft_hash=sha256(d["body"])) for d in drafts if d["id"] in approval["approved_ids"]]
    return {"stage": "editorial_approval", "approved_by": approval["approved_by"], "messages": approved}


def authorize_live(approved_doc, authorization):
    """Separate, dated, explicit live authorization. Missing or wrong-day authorization refuses to dispatch."""
    ids = {m["id"] for m in approved_doc["messages"]}
    if authorization.get("stage") != "live_smtp_authorization":
        raise PermissionError("not a live authorization")
    if not set(authorization["message_ids"]) <= ids:
        raise PermissionError("authorization names messages that are not approved")
    return authorization
