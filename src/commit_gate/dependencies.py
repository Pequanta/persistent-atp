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


def check_supplied_use(graph, cert_id, fields, receipt, load):
    """A replay-accepted parent must also demonstrate any declared reuse."""
    import json
    for link in graph.edges_to(cert_id, "PROVED_BY"):
        claim = graph.node(link.src_id)
        if claim.fields.get("status") != "lean-verified":
            continue
        edges = {edge.dst_id:edge for edge in graph.edges_from(claim.node_id, "DEPENDS_ON")
                 if edge.fields.get("kind") == "supplied"}
        for certified in graph.edges_from(cert_id, "CERTIFIES"):
            declaration = graph.node(certified.dst_id)
            ref = declaration.fields.get("lemma_reuse_artifact")
            if not edges and not ref:
                continue
            if not ref:
                raise ValueError("supplied dependencies need an explicit parent binding")
            binding = json.loads(load(ref))
            items = binding.get("lemmas", [binding])
            names = [item["lean_name"] for item in items]
            if (not 1 <= len(items) <= 2 or len(set(names)) != len(items)
                    or binding["environment_hash"] != fields["environment_hash"]
                    or len({item["claim_id"] for item in items}) != len(items)):
                raise ValueError("invalid parent dependency binding")
            if edges and set(edges) != {item["claim_id"] for item in items}:
                raise ValueError("supplied dependency set differs from parent binding")
            for key, edge in edges.items():
                item = next(item for item in items if item["claim_id"] == key)
                certificate = graph.node(item["certificate_id"])
                replay = graph.node(item["replay_id"])
                if (edge.fields["certificate_id"] != certificate.node_id or edge.fields["replay_id"] != replay.node_id
                        or not any(e.dst_id == certificate.node_id for e in graph.edges_from(key, "PROVED_BY"))
                        or not any(e.dst_id == replay.node_id for e in graph.edges_from(certificate.node_id, "REPLAYED_BY"))
                        or certificate.fields["status"] != "replay-accepted" or replay.fields["status"] != "verified"
                        or certificate.fields["environment_hash"] != fields["environment_hash"]
                        or certificate.fields["source_declaration"] != item["lean_name"]):
                    raise ValueError("supplied dependency certificate or replay changed")
                previous = json.loads(load(replay.fields["attestation_artifact_hash"]))
                source = previous["verification_cost"]["axiom_audit"]["source"]
                if (edge.fields["source_version"] != item["native_replay_source_hash"]
                        or edge.fields["source_version"] != "sha256:" + hashlib.sha256(source.encode()).hexdigest()):
                    raise ValueError("supplied dependency source version changed")
            native = receipt["verification_cost"]["axiom_audit"]
            compiler = native.get("declaration")
            if compiler and not set(names) <= set(compiler["proof"]):
                raise ValueError("compiled parent omits a supplied lemma")
            expected = {"claim_id": claim.node_id, "certificate_id": cert_id,
                "certificate_hash": fields["artifact_hash"], "environment_hash": fields["environment_hash"],
                "source_artifact_hash": fields["source_artifact_hash"], "lemma_binding_artifact": ref,
                "parent_name": declaration.fields["lean_name"], "lemma_name": names if "lemmas" in binding else names[0],
                "source_hash": "sha256:" + hashlib.sha256(native["source"].encode()).hexdigest()}
            for attached in graph.edges_from(claim.node_id, "HAS_ARTIFACT"):
                node = graph.node(attached.dst_id)
                if node is None or node.label != "Artifact":
                    raise ValueError("missing parent evidence artifact: " + attached.dst_id)
                if node.fields.get("format") != "persistent-atp-lemma-use-audit-v1":
                    continue
                audit = json.loads(load(node.node_id))
                if (audit.get("used") is True and type(audit.get("exit_code")) is int and audit["exit_code"] == 0
                        and all(audit.get(k) == value for k, value in expected.items())):
                    break
            else:
                raise ValueError("parent promotion needs a matching successful lemma-use audit")
