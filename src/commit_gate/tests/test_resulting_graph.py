"""Regression cases for mutations across proposals, including score-only creation."""
from dataclasses import replace

import pytest

from commit_gate.gate import CommitGate
from commit_gate.ops import AddEdge, SetField, UpsertNode
from commit_gate.reasons import Reason
from commit_gate.state import MemoryView
from commit_gate.store import JournalStore
from commit_gate.tests.test_soundness_gates import propose, wire
from commit_gate.validate import validate_proposal


@pytest.fixture
def commit():
    store = JournalStore()
    gate = CommitGate(MemoryView(), store)
    token = store.acquire_lease("p1", "lease-1", actor="coordinator-1", worker_class="coordinator")

    def submit(*ops):
        old = store.head("p1")
        result = gate.commit(replace(propose(*ops), base_revision=old[0], fencing_token=token))
        if not result.accepted:
            assert store.head("p1") == old
        return result

    yield submit
    store.close()


def state(key, status="open"):
    return UpsertNode("FormalState", key, {"status": status})


def tactic(key, children, **fields):
    return UpsertNode("TacticApplication", key, {
        "executor_result": "lean-accepted", "subgoal_count": len(children),
        "produced_goal_ids": children, "tactic_label": "constructor", **fields})


def leaf(key):
    return [tactic(key+"t", [], status="closed"), AddEdge("HAS_TACTIC", key, key+"t", key+"e"),
            AddEdge("CLOSES_STATE", key+"t", key, key+"c")]


@pytest.mark.parametrize("variant", ["valid", "omitted", "reordered", "open", "cycle", "wrong-source", "or"])
def test_complete_finite_branch(commit, variant):
    children = [f"p1/s{i}" for i in range(5)]
    ops = [state("p1/r", "formally-closed")]
    for key in children:
        if variant == "open" and key == children[2]:
            ops.append(state(key))
        else:
            ops.extend([state(key, "formally-closed"), *leaf(key)])
    if variant in {"cycle", "or"}:
        children[2] = "p1/r"
    ops.extend([tactic("p1/t", children, status="open" if variant == "or" else "closed"),
                AddEdge("HAS_TACTIC", "p1/r", "p1/t", "p1/e")])
    for i, key in enumerate(reversed(children) if variant == "reordered" else children):
        if variant == "omitted" and i == 2:
            continue
        ops.append(AddEdge("FORMAL_REQUIRES", "p1/t", key, f"p1/e{i}", {"child_index": i}))
    if variant == "wrong-source":
        ops[4] = replace(ops[4], dst_id="p1/r")
    if variant == "or":
        ops.extend(leaf("p1/r"))
    result = commit(*ops)
    assert result.accepted == (variant in {"valid", "or"}), result.rejections


def test_reassertion_cannot_add_another_slot(commit):
    t = tactic("p1/a", ["p1/y"])
    link = AddEdge("FORMAL_REQUIRES", "p1/a", "p1/y", "p1/e", {"child_index": 0})
    assert commit(state("p1/y"), state("p1/z"), t, link).accepted
    assert commit(t, link).accepted
    assert not commit(t, replace(link, dst_id="p1/z", edge_id="p1/e2")).accepted


def test_creation_and_updates(commit):
    assert not commit(tactic("p1/a", [], subgoal_count=False)).accepted
    assert not commit(tactic("p1/a", [], executor_result="lean-rejected",
                             status="closed", diagnostic_artifact="sha256:"+"a"*64)).accepted
    assert not commit(UpsertNode("FormalState", "p1/x", {
        "gnn_tactic_prior": .99, "status": "lean-verified"})).accepted
    assert commit(state("p1/x")).accepted
    assert not commit(SetField("FormalState", "p1/x", "exact_state_hash", "x", prior=None)).accepted


def test_verified_dependencies_cannot_drift():
    view = MemoryView()
    wire(view, claim_status="lean-verified")
    view.add_node("p1/b", "Claim", {"status": "lean-verified"})
    view.add_node("p1/c", "Claim", {"status": "lean-verified"})
    view.add_edge("DEPENDS_ON", "p1/claim1", "p1/b", "p1/ab")
    view.add_edge("DEPENDS_ON", "p1/b", "p1/c", "p1/bc")
    for op in (AddEdge("DEPENDS_ON", "p1/claim1", "p1/c", "p1/ac"),
               SetField("Claim", "p1/c", "status", "stale", prior="lean-verified")):
        assert Reason.DEPENDENCY_INVALID in {r.reason for r in validate_proposal(propose(op), view)}
    assert not validate_proposal(propose(*[
        SetField("Claim", key, "status", "stale", prior="lean-verified")
        for key in ("p1/claim1", "p1/b", "p1/c")]), view)


def test_withdrawal_closes_a_diamond_and_preserves_unrelated_claim():
    from commit_gate.dependencies import withdrawal_ops
    view = MemoryView()
    for key in "abcde":
        view.add_node("p1/" + key, "Claim", {"status": "lean-verified"})
    for edge in ("ab", "ac", "bd", "cd"):
        view.add_edge("DEPENDS_ON", "p1/" + edge[0], "p1/" + edge[1], "p1/" + edge)
    changes = withdrawal_ops(view, "p1", "p1/d")
    assert [(op.node_id, op.value) for op in changes] == [
        ("p1/a", "tainted"), ("p1/b", "tainted"), ("p1/c", "tainted"), ("p1/d", "stale")]
    assert not validate_proposal(propose(*changes), view)
    with pytest.raises(ValueError):
        withdrawal_ops(view, "other", "p1/d")


def test_declaration_metadata_is_bound_to_replay_source():
    from commit_gate.dependencies import declaration_metadata
    from artifacts.hashing import hash_content
    source = "theorem target : True := by exact bridge"
    metadata = {"name": "target", "format": "lean-proof-constants-v1", "proof": ["bridge"],
                "header": "theorem target : True", "levels": [], "type": ["True"],
                "source_hash": hash_content(source.encode())}
    audit = {"source": source, "declaration": metadata}
    assert declaration_metadata(audit, "target") == metadata
    assert declaration_metadata({}, "target") is None
    for change in ({"levels": [False]}, {"type": None}, {"proof": ["a", "a"]},
                   {"name": "other"}, {"source_hash": "wrong"}):
        with pytest.raises(ValueError):
            declaration_metadata({**audit, "declaration": {**metadata, **change}}, "target")


def test_production_gate_disallows_legacy_promotion():
    from commit_gate.artifact_refs import check_artifact_references
    from commit_gate.tests.test_soundness_gates import promote
    view = MemoryView()
    wire(view)
    rejected = check_artifact_references(propose(promote()), view, None, require_managed_reviews=True)
    assert rejected and "complete review" in rejected[0].detail
