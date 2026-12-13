"""Check final AND/OR evidence and dependent claims on the proposed overlay."""
from collections import defaultdict, deque

from .ops import AddEdge, RemoveEdge, SetField, UpsertNode
from .reasons import Reason, Rejection
from .state import JournalOverlayView

_CLOSED = {"formally-closed", "lean-verified"}


def check_graph(proposal, view):
    graph = JournalOverlayView(view, proposal.base_revision or 0, proposal.ops)
    states, tactics, claims = set(), set(), set()
    for op in proposal.ops:
        if isinstance(op, (UpsertNode, SetField)):
            if op.label == "FormalState":
                states.add(op.node_id)
            elif op.label == "TacticApplication":
                tactics.add(op.node_id)
            elif op.label == "Claim":
                claims.add(op.node_id)
            continue
        edge = op if isinstance(op, AddEdge) else view.edge(op.edge_id)
        if edge is None:
            continue
        if edge.rel_type == "DEPENDS_ON":
            claims.add(edge.src_id)
            old = view.node(edge.src_id)
            if old and old.fields.get("status") == "lean-verified" and (
                isinstance(op, RemoveEdge) or view.edge(edge.edge_id) is None
            ):
                yield Rejection(Reason.DEPENDENCY_INVALID, "verified claim dependencies are immutable")
        if edge.rel_type in {"HAS_TACTIC", "CLOSES_STATE", "FORMAL_REQUIRES"}:
            if isinstance(op, RemoveEdge) and (edge.rel_type != "HAS_TACTIC" or (
                    view.node(edge.dst_id) and view.node(edge.dst_id).fields.get("executor_result"))):
                yield Rejection(Reason.IMMUTABLE_FIELD_OVERWRITE, "formal evidence cannot be removed")
            tactics.add(edge.dst_id if edge.rel_type == "HAS_TACTIC" else edge.src_id)
    yield from _dependencies(graph, claims)
    if states or tactics:
        yield from _closure(graph, states, tactics)


def _dependencies(graph, claims):
    # A changed prerequisite must be tainted together with its verified users.
    # Examine both directions without recursing on a potentially cyclic graph.
    pending = list(claims)
    parents = defaultdict(set)
    remaining = {}
    while pending:
        key = pending.pop()
        if key in remaining:
            continue
        node = graph.node(key)
        active = node and node.fields.get("status") == "lean-verified"
        children = {e.dst_id for e in graph.edges_from(key, "DEPENDS_ON")} if active else set()
        remaining[key] = len(children)
        for target in children:
            record = graph.node(target)
            if not record or record.fields.get("status") != "lean-verified":
                yield Rejection(Reason.DEPENDENCY_INVALID, f"{key} has an unverified dependency {target}")
            parents[target].add(key)
            pending.append(target)
        pending.extend(e.src_id for e in graph.edges_to(key, "DEPENDS_ON"))
    ready = [key for key, count in remaining.items() if not count]
    while ready:
        for parent in parents[ready.pop()]:
            remaining[parent] -= 1
            if remaining[parent] == 0:
                ready.append(parent)
    if any(remaining.values()):
        yield Rejection(Reason.DEPENDENCY_INVALID, "verified dependencies contain a cycle")


def _closure(graph, states, tactics):
    # Include ancestors affected by changes and descendants needed as evidence.
    # A finite derivation starts at real leaves. A self-supporting cycle never
    # reaches the queue, while one proved alternative is enough for an OR node.
    need_states, need_tactics = list(states), list(tactics)
    checked_states, checked_tactics = set(), set()
    required_states, required_tactics = set(), set()
    parents = defaultdict(list)
    sources, left = {}, {}
    ready = deque()
    while need_states or need_tactics:
        if need_states:
            key = need_states.pop()
            if key in checked_states:
                continue
            checked_states.add(key)
            state = graph.node(key)
            if state is None:
                continue  # endpoint validation reports missing nodes
            need_tactics.extend(e.src_id for e in graph.edges_to(key, "FORMAL_REQUIRES"))
            if state.fields.get("status") in _CLOSED:
                required_states.add(key)
                need_tactics.extend(e.dst_id for e in graph.edges_from(key, "HAS_TACTIC"))
                if state.fields["status"] == "lean-verified" and not _verified_root(graph, key):
                    yield Rejection(Reason.PROMOTION_WITHOUT_REPLAY, f"{key} lacks a replayed root certificate")
            continue

        key = need_tactics.pop()
        if key in checked_tactics:
            continue
        checked_tactics.add(key)
        tactic = graph.node(key)
        if tactic is None:
            continue
        fields = tactic.fields
        src = [e.src_id for e in graph.edges_to(key, "HAS_TACTIC")]
        closes = [e.dst_id for e in graph.edges_from(key, "CLOSES_STATE")]
        children = graph.edges_from(key, "FORMAL_REQUIRES")
        count = fields.get("subgoal_count")
        if count is None and "executor_result" not in fields and not children and not closes and fields.get("status") != "closed":
            continue  # pending scheduler move, no execution evidence yet
        slots = [e.fields.get("child_index") for e in children]
        if (type(count) is not int or count != len(children)
                or any(type(i) is not int for i in slots) or sorted(slots) != list(range(len(children)))):
            yield Rejection(Reason.SUBGOAL_COUNT_MISMATCH, f"{key} has inconsistent persisted child slots")
            continue
        ids = [e.dst_id for e in sorted(children, key=lambda e: e.fields["child_index"])]
        if "produced_goal_ids" in fields and fields["produced_goal_ids"] != ids:
            yield Rejection(Reason.SUBGOAL_INDEX_INVALID, f"{key} ordered children differ from produced goals")
        accepted = fields.get("executor_result") == "lean-accepted"
        closed = fields.get("status") == "closed"
        if closed:
            required_tactics.add(key)
        if len(src) > 1 or closes and (len(src) != 1 or closes != src or count or not accepted):
            yield Rejection(Reason.ORPHAN_CLOSURE_EDGE, f"{key} closure does not match a unique source")
        if not accepted or len(src) != 1:
            continue
        need_states.append(src[0])
        if fields.get("status") in {"dead", "refuted", "reopened", "exhausted", "dominated"}:
            continue
        sources[key] = src[0]
        left[key] = count
        if count == 0 and closes == src:
            ready.append(key)
        for child in ids:
            need_states.append(child)
            parents[child].append(key)

    proved = set()
    while ready:
        tactic = ready.popleft()
        required_tactics.discard(tactic)
        state = sources[tactic]
        if state in proved or state not in required_states:
            continue
        proved.add(state)
        for parent in parents[state]:
            left[parent] -= 1
            if left[parent] == 0:
                ready.append(parent)
    missing = (required_states - proved) | required_tactics
    if missing:
        yield Rejection(Reason.UNSUPPORTED_CLOSURE, f"{min(missing)} lacks a finite successful branch")


def _verified_root(graph, state_id):
    for root in graph.edges_to(state_id, "HAS_ROOT"):
        for link in graph.edges_from(root.src_id, "PRODUCED_CERTIFICATE"):
            cert = graph.node(link.dst_id)
            if not cert or cert.fields.get("status") != "replay-accepted":
                continue
            for edge in graph.edges_to(link.dst_id, "PROVED_BY"):
                claim = graph.node(edge.src_id)
                if claim and claim.fields.get("status") == "lean-verified":
                    return True
    return False
