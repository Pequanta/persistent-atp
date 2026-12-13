"""Compiler evidence and explicit, atomic withdrawal of a verified prerequisite."""
import hashlib

from .ops import SetField


def declaration_metadata(audit, name):
    """Old providers may omit metadata. Malformed new records are never inferred."""
    if "declaration" not in audit:
        return None
    record = audit["declaration"]
    if (not isinstance(record, dict) or record.get("format") != "lean-proof-constants-v1"
            or record.get("name") != name or not isinstance(record.get("header"), str)
            or not record["header"] or record["header"] not in audit["source"]
            or record.get("source_hash") != "sha256:" + hashlib.sha256(audit["source"].encode()).hexdigest()):
        raise ValueError("compiler metadata differs from replay declaration or source")
    for field in ("proof", "type", "levels"):
        entries = record.get(field)
        if (not isinstance(entries, list) or any(not isinstance(x, str) or not x for x in entries)
                or len(set(entries)) != len(entries) or field != "levels" and entries != sorted(entries)):
            raise ValueError("invalid compiler declaration constants or universe levels")
    return record


def withdrawal_ops(view, proof_id, claim_id):
    """Prepare one deterministic change for the full reverse dependency cone."""
    pending, visited = [claim_id], set()
    while pending:
        key = pending.pop()
        if key in visited:
            continue
        node = view.node(key)
        if not key.startswith(proof_id + "/") or not node or node.label != "Claim":
            raise ValueError("withdrawal requires a same-proof claim")
        if node.fields.get("status") != "lean-verified":
            if key == claim_id:
                raise ValueError("withdrawal requires a verified prerequisite")
            continue
        visited.add(key)
        pending.extend(e.src_id for e in view.edges_to(key, "DEPENDS_ON"))
    return tuple(SetField("Claim", key, "status", "stale" if key == claim_id else "tainted",
                          prior="lean-verified") for key in sorted(visited))
