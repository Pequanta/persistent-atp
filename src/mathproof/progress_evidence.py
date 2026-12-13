"""Traverse only the provider's declared diagnostic formats, with finite budgets."""
import hashlib
import json
import re

MAX_PARTS = 128
MAX_BYTES = 64 * 1024 * 1024


def nested_evidence(result, read):
    """Load and verify the environment and MCTS evidence under one result.

    Return a digest-to-bytes map ready for offline admission. No inference about
    closure or resumability is made from this evidence.
    """
    found = {}
    total = 0

    def fetch(key):
        nonlocal total
        if not isinstance(key, str) or not re.fullmatch("sha256:[a-f0-9]{64}", key):
            raise ValueError("invalid nested evidence address")
        if key not in found:
            raw = read(key)
            total += len(raw)
            if total > MAX_BYTES or "sha256:" + hashlib.sha256(raw).hexdigest() != key:
                raise ValueError("nested evidence exceeds the bound or differs from its digest")
            found[key] = raw
        return found[key]

    summaries = [a["sha256"] for a in result["artifacts"] if a["role"] == "search-summary"]
    if not summaries:
        return {}
    if len(summaries) != 1:
        raise ValueError("ambiguous search summary")
    summary = json.loads(read(summaries[0]))
    if "environment_evidence_hash" in summary:
        evidence = json.loads(fetch(summary["environment_evidence_hash"]))
        if evidence["environment_hash"] != result["environment_hash"]:
            raise ValueError("different search environment in nested evidence")
    if "obligation_progress_hash" not in summary:
        return found
    body = json.loads(fetch(summary["obligation_progress_hash"]))
    expected = {key: result[key] for key in ("run_id", "proof_id", "declaration_id",
                                            "environment_hash", "input_artifact_hash", "root_state_id")}
    expected.update(format="maths-ai-mcts-obligation-progress-v1", attempt=result["attempts"],
                    certificate_hash=(result.get("certificate") or {}).get("artifact_hash"))
    if any(body.get(key) != value for key, value in expected.items()):
        raise ValueError("progress evidence belongs to a different attempt")
    graph = body["graph"]
    if graph is None:
        if body.get("capture") != "unavailable":
            raise ValueError("missing progress graph")
    elif "encoding" in graph:
        parts, size = graph["parts"], graph["bytes"]
        if (graph["encoding"] != "maths-ai-mcts-progress-pages-v1"
                or not isinstance(parts, list) or not 0 < len(parts) <= MAX_PARTS
                or type(size) is not int or not 0 < size <= MAX_BYTES):
            raise ValueError("invalid progress page manifest")
        digest = hashlib.sha256()
        remaining = size
        for key in parts:
            block = fetch(key)
            remaining -= len(block)
            if not block or remaining < 0:
                raise ValueError("invalid progress page size")
            digest.update(block)
        if remaining or "sha256:" + digest.hexdigest() != graph["sha256"]:
            raise ValueError("incomplete or reordered progress pages")
    return found
