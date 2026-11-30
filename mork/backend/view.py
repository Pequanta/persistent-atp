"""The commit gate's live graph contract backed by the MORK FFI space."""

from __future__ import annotations

import json
from functools import wraps
from threading import RLock, local
from typing import Any, Iterator, Mapping

from commit_gate.apply import apply_ops
from commit_gate.state import EdgeRecord, MemoryView, NodeRecord, ReadView
from mork.atoms import (
    edge_atoms,
    encode,
    extract_local_id,
    extract_proof_id,
    field_atom,
    node_atoms,
    projected_atom,
)

from .ffi import MorkError, MorkSpace

__all__ = ["MorkView", "ProjectionUnavailable", "decode", "encode", "tokens"]


def decode(token: str) -> Any:
    """Decode one JSON atom slot, preserving hand-authored bare symbols."""
    if token.startswith("(json-chunks ") and token.endswith(")"):
        try:
            return json.loads(_chunk_text(token))
        except (ValueError, TypeError):
            return token
    try:
        return json.loads(token)
    except json.JSONDecodeError:
        return token


def tokens(sexpr: str) -> list[str]:
    """Split the top-level slots of one s-expression, respecting quoting."""
    text = sexpr.strip()
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]

    found: list[str] = []
    current: list[str] = []
    depth = 0
    in_string = False
    escaped = False

    for character in text:
        if escaped:
            current.append(character)
            escaped = False
        elif character == "\\":
            current.append(character)
            escaped = True
        elif in_string:
            current.append(character)
            if character == '"':
                in_string = False
        elif character == '"':
            current.append(character)
            in_string = True
        elif character == "(":
            depth += 1
            current.append(character)
        elif character == ")":
            depth -= 1
            current.append(character)
        elif character.isspace() and depth == 0:
            if current:
                found.append("".join(current))
                current = []
        else:
            current.append(character)

    if current:
        found.append("".join(current))
    return found


def _chunk_text(token: str) -> str:
    if token.startswith("(json-chunks ") and token.endswith(")"):
        return "".join(_chunk_text(part) for part in tokens(token)[1:])
    chunk = json.loads(token)
    if not isinstance(chunk, str):
        raise ValueError("JSON chunk is not text")
    return chunk


class ProjectionUnavailable(MorkError):
    """A native write was interrupted. The gate must replay this proof."""


# MORK has one native space per process, even across different wrappers.
_projection_lock = RLock()
_incomplete: dict[str, int] = {}
_writer = local()


def _graph_read(key):
    def decorate(method):
        @wraps(method)
        def read(self, *args, **kwargs):
            identity = args[0] if args else kwargs[key]
            proof = extract_proof_id(identity)
            with _projection_lock:
                shared_read = identity.startswith("sha256:") and not getattr(_writer, "active", False)
                if proof in _incomplete or (_incomplete and shared_read):
                    raise ProjectionUnavailable(f"projection for {identity!r} requires journal repair")
                return method(self, *args, **kwargs)
        return read
    return decorate


class MorkView:
    """Read and write all proofs in the process-wide MORK space.

    Every graph atom is proof-scoped. Node and edge writes also maintain the
    committed-layer atoms and reverse-edge index used by the current rule set.
    """

    def __init__(self, space: MorkSpace):
        self._space = space

    # ---------------------------------------------------------------- reads

    @_graph_read("proof_id")
    def nodes(
        self, proof_id: str, label: str | None = None
    ) -> tuple[NodeRecord, ...]:
        """All nodes in one proof, optionally restricted by label."""
        proof = encode(proof_id)
        if label is None:
            rows = self._space.match(
                f"(node {proof} $id $label)", "($id $label)"
            )
            identities = (
                tuple(decode(token) for token in tokens(row)) for row in rows
            )
        else:
            rows = self._space.match(
                f"(node {proof} $id {encode(label)})", "$id"
            )
            identities = ((decode(row), label) for row in rows)

        records = [
            NodeRecord(
                f"{proof_id}/{local_id}",
                node_label,
                dict(self._read_fields("field", proof_id, local_id)),
            )
            for local_id, node_label in identities
        ]
        return tuple(sorted(records, key=lambda record: record.node_id))

    @_graph_read("proof_id")
    def edges(
        self, proof_id: str, rel_type: str | None = None
    ) -> tuple[EdgeRecord, ...]:
        """All edges in one proof, optionally restricted by relationship type."""
        proof = encode(proof_id)
        if rel_type is None:
            rows = self._space.match(
                f"(edge {proof} $eid $rel $src $dst)",
                "($eid $rel $src $dst)",
            )
            identities = (
                tuple(decode(token) for token in tokens(row)) for row in rows
            )
        else:
            rows = self._space.match(
                f"(edge {proof} $eid {encode(rel_type)} $src $dst)",
                "($eid $src $dst)",
            )
            identities = (
                (decoded[0], rel_type, decoded[1], decoded[2])
                for row in rows
                if (decoded := tuple(decode(token) for token in tokens(row)))
            )

        records = [
            self._edge_record(proof_id, local_edge, relation, local_src, local_dst)
            for local_edge, relation, local_src, local_dst in identities
        ]
        return tuple(sorted(records, key=lambda record: record.edge_id))

    def list_nodes(
        self, proof_id: str, label: str | None = None
    ) -> tuple[NodeRecord, ...]:
        """The shared `ReadView` enumeration; same records as `nodes()`."""
        return self.nodes(proof_id, label)

    def list_edges(
        self, proof_id: str, rel_type: str | None = None
    ) -> tuple[EdgeRecord, ...]:
        """The shared `ReadView` enumeration; same records as `edges()`."""
        return self.edges(proof_id, rel_type)

    @_graph_read("proof_id")
    def snapshot(self, proof_id: str) -> tuple[int, ReadView]:
        """Copy one proof at a stable projected revision for validation."""
        revision = self.projected_revision(proof_id)
        clone = MemoryView()
        for node in self.nodes(proof_id):
            clone.add_node(node.node_id, node.label, node.fields)
        for edge in self.edges(proof_id):
            clone.add_edge(edge.rel_type, edge.src_id, edge.dst_id, edge.edge_id, edge.fields)
        return revision, clone

    @_graph_read("node_id")
    def node(self, node_id: str) -> NodeRecord | None:
        proof_id = extract_proof_id(node_id)
        local_id = extract_local_id(node_id)
        labels = self._space.match(
            f"(node {encode(proof_id)} {encode(local_id)} $label)", "$label"
        )
        if not labels:
            return None
        return NodeRecord(
            node_id,
            decode(labels[0]),
            dict(self._read_fields("field", proof_id, local_id)),
        )

    @_graph_read("edge_id")
    def edge(self, edge_id: str) -> EdgeRecord | None:
        proof_id = extract_proof_id(edge_id)
        local_id = extract_local_id(edge_id)
        rows = self._space.match(
            f"(edge {encode(proof_id)} {encode(local_id)} $rel $src $dst)",
            "($rel $src $dst)",
        )
        if not rows:
            return None
        rel_type, src, dst = (decode(token) for token in tokens(rows[0]))
        return self._edge_record(proof_id, local_id, rel_type, src, dst)

    @_graph_read("node_id")
    def edges_from(self, node_id: str, rel_type: str) -> tuple[EdgeRecord, ...]:
        # Content addresses can be referenced by edges owned by several proofs.
        proof = (
            "$proof" if node_id.startswith("sha256:")
            else encode(extract_proof_id(node_id))
        )
        local_src = extract_local_id(node_id)
        rows = self._space.match(
            f"(edge {proof} $eid {encode(rel_type)} "
            f"{encode(local_src)} $dst)",
            f"({proof} $eid $dst)",
        )
        records = []
        for row in rows:
            proof_token, edge_token, dst_token = tokens(row)
            records.append(
                self._edge_record(
                    decode(proof_token),
                    decode(edge_token),
                    rel_type,
                    local_src,
                    decode(dst_token),
                )
            )
        return tuple(records)

    @_graph_read("node_id")
    def edges_to(self, node_id: str, rel_type: str) -> tuple[EdgeRecord, ...]:
        """Read incoming edges through the materialized reverse-edge index."""
        proof = (
            "$proof" if node_id.startswith("sha256:")
            else encode(extract_proof_id(node_id))
        )
        local_dst = extract_local_id(node_id)
        rows = self._space.match(
            f"(rev-edge {proof} {encode(local_dst)} "
            f"{encode(rel_type)} $src $eid)",
            f"({proof} $eid $src)",
        )
        records = []
        for row in rows:
            proof_token, edge_token, src_token = tokens(row)
            records.append(
                self._edge_record(
                    decode(proof_token),
                    decode(edge_token),
                    rel_type,
                    decode(src_token),
                    local_dst,
                )
            )
        return tuple(records)

    @_graph_read("proof_id")
    def atoms(self, proof_id: str) -> list[str]:
        """Every canonical graph atom for one proof, sorted."""
        proof = encode(proof_id)
        shapes = [
            f"(node {proof} $id $label)",
            f"(field {proof} $id $name $value)",
            f"(edge {proof} $eid $rel $src $dst)",
            f"(rev-edge {proof} $dst $rel $src $eid)",
            f"(efield {proof} $eid $name $value)",
            f"(layer {proof} $entity $kind)",
            f"(projected {proof} $revision)",
        ]
        return sorted(
            atom for shape in shapes for atom in self._space.match(shape, shape)
        )

    # --------------------------------------------------------------- writes

    def add_node(
        self, node_id: str, label: str, fields: Mapping[str, Any] | None = None
    ) -> None:
        """Replace one node family and restore its derived state reference."""
        proof_id = extract_proof_id(node_id)
        local_id = extract_local_id(node_id)
        self._replace(f"(node {encode(proof_id)} {encode(local_id)} $label)")
        self._replace(f"(field {encode(proof_id)} {encode(local_id)} $name $value)")
        self._replace(
            f"(layer {encode(proof_id)} {encode(local_id)} $kind)"
        )
        self._space.add(*node_atoms(node_id, label, fields))
        self._sync_state_reference(node_id)

    def set_field(self, node_id: str, name: str, value: Any) -> None:
        proof_id = extract_proof_id(node_id)
        local_id = extract_local_id(node_id)
        self._write_field("field", proof_id, local_id, name, value)

    def add_edge(
        self,
        rel_type: str,
        src_id: str,
        dst_id: str,
        edge_id: str,
        fields: Mapping[str, Any] | None = None,
    ) -> None:
        """Replace an edge and all generated atoms as one logical family."""
        previous = self.edge(edge_id)
        self._remove_edge_family(edge_id)
        self._space.add(*edge_atoms(rel_type, src_id, dst_id, edge_id, fields))

        if previous is not None:
            affected = self._state_reference_node(previous)
            if affected is not None:
                self._sync_state_reference(affected)
        affected = self._state_reference_node(
            EdgeRecord(edge_id, rel_type, src_id, dst_id, dict(fields or {}))
        )
        if affected is not None:
            self._sync_state_reference(affected)

    def remove_edge(self, edge_id: str) -> None:
        previous = self.edge(edge_id)
        self._remove_edge_family(edge_id)
        if previous is not None:
            affected = self._state_reference_node(previous)
            if affected is not None:
                self._sync_state_reference(affected)

    # ----------------------------------------------------------------- mark

    def projected_revision(self, proof_id: str) -> int:
        with _projection_lock:
            if proof_id in _incomplete:
                return _incomplete[proof_id]
            marks = self._space.match(f"(projected {encode(proof_id)} $revision)", "$revision")
            return max((int(decode(mark)) for mark in marks), default=0)

    @_graph_read("proof_id")
    def record_projected(self, proof_id: str, revision: int) -> None:
        if revision <= self.projected_revision(proof_id):
            return
        self._replace(f"(projected {encode(proof_id)} $revision)")
        self._space.add(projected_atom(proof_id, revision))

    def apply_projected_event(self, proof_id, revision, ops):
        """Publish one complete journal event, including its watermark."""
        with _projection_lock:
            previous = self.projected_revision(proof_id)
            if revision <= previous:
                return
            if revision != previous + 1:
                raise ValueError(f"expected projection revision {previous + 1}, got {revision}")
            # Only the writer holds the lock here. Permit its own reads while
            # replaying and restore invalidation if the repair also fails.
            repairing = _incomplete.pop(proof_id, None) is not None
            generation = MorkSpace.write_generation
            _writer.active = True
            try:
                apply_ops(self, ops)
                self.record_projected(proof_id, revision)
            except BaseException:
                if repairing or MorkSpace.write_generation != generation:
                    _incomplete[proof_id] = previous
                raise
            finally:
                _writer.active = False

    # -------------------------------------------------------------- helpers

    def _read_fields(
        self, kind: str, proof_id: str, local_id: str
    ) -> Iterator[tuple[str, Any]]:
        rows = self._space.match(
            f"({kind} {encode(proof_id)} {encode(local_id)} $name $value)",
            "($name $value)",
        )
        for row in rows:
            name, value = tokens(row)
            yield decode(name), decode(value)

    def _write_field(
        self, kind: str, proof_id: str, local_id: str, name: str, value: Any
    ) -> None:
        self._clear_field(kind, proof_id, local_id, name)
        self._space.add(field_atom(kind, proof_id, local_id, name, value))

    def _clear_field(self, kind: str, proof_id: str, local_id: str, name: str) -> None:
        self._replace(
            f"({kind} {encode(proof_id)} {encode(local_id)} {encode(name)} $value)"
        )

    def _remove_edge_family(self, edge_id: str) -> None:
        proof_id = extract_proof_id(edge_id)
        local_id = extract_local_id(edge_id)
        self._replace(
            f"(edge {encode(proof_id)} {encode(local_id)} $rel $src $dst)"
        )
        self._replace(
            f"(rev-edge {encode(proof_id)} $dst $rel $src {encode(local_id)})"
        )
        self._replace(
            f"(efield {encode(proof_id)} {encode(local_id)} $name $value)"
        )
        self._replace(
            f"(layer {encode(proof_id)} {encode(f'edge:{local_id}')} $kind)"
        )

    def _replace(self, pattern: str) -> None:
        for atom in self._space.match(pattern, pattern):
            self._space.remove(atom)

    def _sync_state_reference(self, node_id: str) -> None:
        node = self.node(node_id)
        if node is None:
            return
        if node.label == "Move":
            candidates = {
                extract_local_id(edge.src_id)
                for edge in self.edges_to(node_id, "PROPOSES")
            }
        elif node.label == "Attempt":
            candidates = {
                extract_local_id(edge.dst_id)
                for edge in self.edges_from(node_id, "ON_STATE")
            }
        else:
            return

        proof_id = extract_proof_id(node_id)
        local_id = extract_local_id(node_id)
        if len(candidates) == 1:
            self._write_field(
                "field", proof_id, local_id, "state_id", next(iter(candidates))
            )
        else:
            self._clear_field("field", proof_id, local_id, "state_id")

    @staticmethod
    def _state_reference_node(edge: EdgeRecord) -> str | None:
        if edge.rel_type == "PROPOSES":
            return edge.dst_id
        if edge.rel_type == "ON_STATE":
            return edge.src_id
        return None

    def _edge_record(
        self,
        proof_id: str,
        local_edge_id: str,
        rel_type: str,
        local_src: str,
        local_dst: str,
    ) -> EdgeRecord:
        return EdgeRecord(
            f"{proof_id}/{local_edge_id}",
            rel_type,
            local_src if local_src.startswith("sha256:") else f"{proof_id}/{local_src}",
            local_dst if local_dst.startswith("sha256:") else f"{proof_id}/{local_dst}",
            dict(self._read_fields("efield", proof_id, local_edge_id)),
        )
