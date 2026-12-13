"""Reconstruct the managed review input from content-addressed evidence."""
import json

from .canon import content_hash


def review_identity(spec, source_hash, statement_hash, formal_statement, informal_statement,
                    imports, declaration_id, claim_id, environment_hash):
    return content_hash(dict(spec=spec, source_hash=source_hash, statement_hash=statement_hash,
        formal_statement=formal_statement, informal_statement=informal_statement, imports=list(imports),
        declaration_id=declaration_id, claim_id=claim_id, environment_hash=environment_hash))


def review_statements(spec, source):
    return (spec["theorem"] + "\n\nCOMPLETE COMMITTED SPECIFICATION:\n" + json.dumps(spec, ensure_ascii=False),
            source + "\nThe unresolved body is only a search placeholder. Review the proposition, not proof completion.")


def check_literal(graph, claim, load):
    fields = claim.fields
    ref = fields["literal_target_hash"]
    if load(ref) != fields["claim_text"].encode("utf-8"):
        raise ValueError("claim text differs from stored literal")
    for target in graph.edges_to(claim.node_id, "HAS_TARGET"):
        original = graph.node(target.src_id).fields.get("target_artifact")
        if original and original != fields.get("theorem_spec_artifact", ref):
            raise ValueError("claim specification differs from the original target")
    if "theorem_spec_artifact" not in fields:
        return None
    spec = json.loads(load(fields["theorem_spec_artifact"]))
    if spec["theorem"] != fields["claim_text"] or spec["assumptions"] != fields.get("assumptions"):
        raise ValueError("claim differs from theorem specification")
    return spec


def check_review(graph, alignment, load):
    """Only managed exact reviews have the complete claim/specification receipt."""
    fields = alignment.fields
    claim_edge, = graph.edges_from(alignment.node_id, "ALIGNS_CLAIM")
    decl_edge, = graph.edges_from(alignment.node_id, "ALIGNS_DECLARATION")
    claim = graph.node(claim_edge.dst_id)
    declaration = graph.node(decl_edge.dst_id)
    spec = check_literal(graph, claim, load)
    if spec is None:
        raise ValueError("managed alignment requires a theorem specification")
    pin, = graph.edges_from(declaration.node_id, "PINNED_ENVIRONMENT")
    env = graph.node(pin.dst_id).fields["environment_hash"]
    source_hash = declaration.fields["lean_source_artifact"]
    source = load(source_hash).decode()
    statement_hash = claim.fields["literal_target_hash"]
    report = json.loads(load(fields["report_artifact"]))
    if "intake_operation_id" not in declaration.fields:
        # Trusted host intake has an independent human report, no model calls.
        expected = {"claim_text": spec["theorem"], "verdict": "aligned", "reviewer": fields["actor"],
                    "lean_name": declaration.fields["lean_name"], "lean_type": declaration.fields["lean_type"],
                    "source_hash": source_hash, "environment_hash": env, "spec_hash": content_hash(spec),
                    "toolchain": graph.node(pin.dst_id).fields["toolchain"]}
        if (any(report.get(k) != v for k, v in expected.items())
                or report.get("relation", "exact") != "exact" or fields.get("relation") != "exact"
                or fields.get("source_hash") != source_hash or fields.get("statement_hash") != statement_hash
                or declaration.fields.get("claim_id") != claim.node_id
                or not isinstance(report.get("rationale"), str) or not report["rationale"].strip()):
            raise ValueError("host review does not bind the supplied statement and source")
        return
    review = report["review"]
    criteria = review["criteria"]
    if (fields.get("statement_hash") != statement_hash or fields.get("source_hash") != source_hash
            or declaration.fields.get("source_hash") != source_hash
            or declaration.fields.get("claim_id") != claim.node_id
            or report["spec_hash"] != content_hash(spec) or report["source_hash"] != source_hash
            or report["environment_hash"] != env or review["reviewer"] != fields["actor"]
            or review["verdict"] != "aligned" or review["lifecycle"] != "reviewed"
            or criteria["relation"] != "exact" or criteria["selected_definitions_match"] is not True
            or criteria["implication_to_target_explicit"] is not True
            or not isinstance(review["reasoning"], str) or not review["reasoning"].strip()):
        raise ValueError("inconsistent managed alignment evidence")
    for key in ("universe_assumptions", "typeclass_assumptions", "classical_assumptions",
                "constructive_assumptions"):
        if not isinstance(criteria[key], list) or not all(isinstance(v, str) and v.strip() for v in criteria[key]):
            raise ValueError("invalid review assumptions")
    imports = [line[7:] for line in source.splitlines() if line.startswith("import ")]
    # A recovered job reads canonical JSON. The initial request preserves the
    # supplied key order. Reconstruct both encodings of the very same spec.
    identity = report["review_identity"]
    for layout in (spec, json.loads(json.dumps(spec, sort_keys=True))):
        informal, formal = review_statements(layout, source)
        if identity == review_identity(spec, source_hash, statement_hash, formal, informal,
                                       imports, declaration.node_id, claim.node_id, env):
            break
    else:
        raise ValueError("review request identity differs from the committed claim")
    last = report["attempts"][-1]
    if (last["identity"] != identity
            or last["status"] != "received" or last["review"] != review
            or last["attempt"] != len(report["attempts"])
            or last["receipt_hash"] != content_hash(dict(identity=identity, attempt=last["attempt"], review=review))):
        raise ValueError("exact review receipt differs from the admitted review request")
