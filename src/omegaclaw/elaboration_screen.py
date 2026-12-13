"""An optional formal-v2 preflight. Equality here affects scheduling only."""
import json
import time

from commit_gate.canon import content_hash
from mathproof.maths_ai_http import MathsAIAPIError
from .candidate_screen import screen


def _inputs(service, initial, outcome, policy):
    if (policy["candidate"] != policy["initial"] or not initial.get("run_id")
            or not initial.get("selected_move_id") or outcome.get("formalization_ready") is not True):
        return None
    run = service.view.node(initial["run_id"])
    parent = service.view.node(initial["selected_move_id"])
    candidate = service.view.node(outcome["declaration_id"])
    if (not run or not parent or not candidate or parent.fields.get("lemma_reuse_artifact")
            or candidate.fields.get("lemma_reuse_artifact") or not run.fields.get("input_artifact_hash")):
        return None
    binding = json.loads(service.artifacts.get(run.fields["provider_binding_artifact"]))
    request = binding["request"]
    if (request["formal_declaration_id"] != parent.node_id or request["run_id"] != run.node_id
            or request["input"].get("artifact_hash") != parent.fields["lean_source_artifact"]):
        return None
    pins = service.view.edges_from(candidate.node_id, "PINNED_ENVIRONMENT")
    env = request["environment_hash"]
    if len(pins) != 1 or service.view.node(pins[0].dst_id).fields.get("environment_hash") != env:
        return None
    old = json.loads(service.artifacts.get(run.fields["input_artifact_hash"]))
    if old.get("environment_hash") != env or old.get("input") != request["input"]:
        return None
    return old, {"protocol_version": 2, "format": "formal-elaborate-v1", "run_id": run.node_id,
        "environment_hash": env, "request_digest": binding["snapshot"]["request_digest"],
        "input": {"kind": "source", "artifact_hash": candidate.fields["lean_source_artifact"],
                  "declaration": candidate.fields["lean_name"], "starting_state": "binders-introduced"},
        "wall_clock_ms": min(30000, policy["candidate"]["wall_clock_ms"])}


def identity(manifest):
    # Exclude theorem names only. Keep all ordered locals, imports, earlier
    # declarations, universes and the elaborated expression.
    seed = manifest["seed"]
    if seed["kind"] != "structured" or not seed["target_sexp"] or not isinstance(seed["locals"], list):
        raise ValueError("missing structured input")
    # The replay fingerprint also includes the originating theorem name.
    return {k: manifest[k] for k in ("environment_id", "environment_hash", "source_imports")} | {
        "statement": {k: manifest["statement"][k] for k in ("expression", "local_names", "universe_levels")},
        "prefix": manifest["native_target"]["prefix"], "target": seed["target_sexp"], "locals": seed["locals"]}


def decision(service, initial, outcome, policy, receipt):
    pair = _inputs(service, initial, outcome, policy)
    if pair is None:
        raise ValueError("elaboration has no matching original search")
    old, request = pair
    candidate = receipt["manifest"]
    if (receipt["format"] != "formal-elaborated-v1" or receipt["request_hash"] != content_hash(request)
            or type(receipt["elapsed_ms"]) is not int or not 0 <= receipt["elapsed_ms"] <= request["wall_clock_ms"]
            or receipt["input_hash"] != content_hash(candidate) or candidate["input"] != request["input"]
            or candidate["environment_hash"] != request["environment_hash"]
            or candidate["source_artifact_hash"] != request["input"]["artifact_hash"]
            or candidate["native_target"]["declaration"] != request["input"]["declaration"]):
        raise ValueError("inconsistent candidate elaboration receipt")
    if identity(old) == identity(candidate):
        return {"format": "persistent-atp-elaboration-screen-v1", "reason": "CANDIDATE_ELABORATES_TO_PARENT",
                "parent": initial["selected_move_id"], "candidate": outcome["declaration_id"],
                "identity_hash": content_hash(identity(old)), "receipt_hash": content_hash(receipt)}
    return None


def observe(service, state, outcome):
    initial, policy = state.get("initial_result") or {}, state["request"]["policy"]
    with service.lock:
        if screen(service.view, initial, outcome, policy):
            return None
        inputs = _inputs(service, initial, outcome, policy)
    if not inputs:
        return None
    _, request = inputs
    client = service.formal.client()
    client.observation_deadline = min(state["request"]["deadline"], time.time() + request["wall_clock_ms"] / 1000)
    try:
        client.upload_artifact(request["input"]["artifact_hash"])
        receipt = client._call("POST", "/formal-elaborate", request)
        with service.lock:
            decision(service, initial, outcome, policy, receipt)
        return receipt
    except (MathsAIAPIError, KeyError, TypeError, ValueError):
        # Old deployments and unsupported goals remain eligible for ordinary search.
        return None
