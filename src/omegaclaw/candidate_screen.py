"""Cheap candidate scheduling checks. No check here promotes or refutes a claim."""
from itertools import product
import re

from commit_gate.canon import content_hash


def _identities(source):
    """Parse a small, closed language of universally quantified binary laws."""
    if not isinstance(source, str) or len(source) > 2048:
        raise ValueError
    words = re.findall(r"[A-Za-z][A-Za-z0-9_]*|[^\s]", source)
    tokens = iter(words)
    current = next(tokens)

    def take(token=None):
        nonlocal current
        old = current
        if old is None or token is not None and old != token:
            raise ValueError
        current = next(tokens, None)
        return old

    def name():
        value = take()
        if not value[0].isalpha() or value in {"Type", "Prop", "Sort"}:
            raise ValueError
        return value

    take("∀")
    opening = take()
    carrier = name()
    take(":")
    take("Type")
    if current == "_":
        take()
    take({"(": ")", "{": "}"}[opening])
    take("(")
    op = name()
    if op == carrier:
        raise ValueError
    for token in (":", carrier, "→", carrier, "→", carrier, ")", ",", "("):
        take(token)

    def law():
        take("∀")
        grouped = current == "("
        if grouped:
            take()
        x, y = name(), name()
        if len({x, y, op, carrier}) != 4:
            raise ValueError
        take(":")
        take(carrier)
        if grouped:
            take(")")
        take(",")

        def term(depth=0):
            if depth > 16:
                raise ValueError
            head = take()
            if head == "(":
                value = term(depth + 1)
                take(")")
                return value
            if head == op:
                return term(depth + 1), term(depth + 1)
            return {x: 0, y: 1}[head]

        lhs = term()
        take("=")
        return lhs, term()

    premise = law()
    take(")")
    take("→")
    conclusion = law()
    if current is not None:
        raise ValueError
    return premise, conclusion


def finite_witness(source):
    """Exhaust the 16 binary operations on two elements, with explicit witnesses."""
    try:
        premise, conclusion = _identities(source)
    except (ValueError, KeyError, StopIteration):
        return None
    pairs = list(product(range(2), repeat=2))
    for table in product(range(2), repeat=4):
        def value(term, pair):
            if isinstance(term, int):
                return pair[term]
            return table[2 * value(term[0], pair) + value(term[1], pair)]

        def holds(law, pair):
            return value(law[0], pair) == value(law[1], pair)

        if all(holds(premise, pair) for pair in pairs):
            for pair in pairs:
                if not holds(conclusion, pair):
                    return {"domain": [0, 1], "table_row_major": list(table), "arguments": list(pair)}
    return None


def screen(view, initial, outcome, policy):
    """Bind the decision to immutable declarations and their environment pins."""
    if not outcome.get("formalization_ready") or not initial.get("selected_move_id"):
        return None
    parent = view.node(initial["selected_move_id"])
    candidate = view.node(outcome["declaration_id"])
    if not parent or not candidate or parent.label != "FormalDeclaration" or candidate.label != "FormalDeclaration":
        return None
    left, right = parent.fields, candidate.fields
    if not right.get("lean_type") or not left.get("lean_type"):
        return None
    identity = {"format": "persistent-atp-candidate-screen-v1",
                "parent": parent.node_id, "candidate": candidate.node_id,
                "types": content_hash([left["lean_type"], right["lean_type"]])}
    witness = finite_witness(right["lean_type"])
    if witness:
        return {**identity, "reason": "CANDIDATE_FINITE_COUNTEREXAMPLE", "witness": witness}
    if (policy["candidate"] != policy["initial"] or left["lean_type"] != right["lean_type"]
            or left.get("lemma_reuse_artifact") or right.get("lemma_reuse_artifact")):
        return None
    def environment(node):
        pins = view.edges_from(node.node_id, "PINNED_ENVIRONMENT")
        if len(pins) == 1:
            return view.node(pins[0].dst_id).fields.get("environment_hash")
    env = environment(parent)
    if env and env == environment(candidate):
        return {**identity, "reason": "CANDIDATE_REPEATS_PARENT", "environment_hash": env}
    return None
