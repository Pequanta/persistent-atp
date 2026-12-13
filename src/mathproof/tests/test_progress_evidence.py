import json

import pytest

from artifacts.hashing import hash_content
from commit_gate.canon import canonical_json
from mathproof.progress_evidence import nested_evidence


@pytest.mark.parametrize("fault", [None, "missing", "order", "hash", "attempt", "env", "size"])
def test_progress_pages_are_bound_to_one_attempt(fault):
    blobs = {}

    def put(raw):
        key = hash_content(raw)
        blobs[key] = raw
        return key

    graph = canonical_json({"replay": None, "states": ["one", "two"]})
    parts = [put(graph[:10]), put(graph[10:])]
    result = dict(run_id="p/fr-1", proof_id="p", declaration_id="p/d", environment_hash="env",
                  input_artifact_hash="input", root_state_id="root")
    progress = dict(result, format="maths-ai-mcts-obligation-progress-v1", attempt=2 if fault == "attempt" else 1,
                    graph=dict(encoding="maths-ai-mcts-progress-pages-v1", parts=parts, sha256=hash_content(graph),
                               bytes=2**32 if fault == "size" else len(graph)))
    if fault == "order":
        parts.reverse()
    if fault == "hash":
        blobs[parts[0]] = b"tampered"
    if fault == "missing":
        del blobs[parts[0]]
    summary = {"obligation_progress_hash": put(canonical_json(progress)),
               "environment_evidence_hash": put(canonical_json({"environment_hash": "wrong" if fault == "env" else "env"}))}
    result.update(attempts=1, artifacts=[{"role": "search-summary", "sha256": put(canonical_json(summary))}])
    if fault:
        with pytest.raises((ValueError, KeyError)):
            nested_evidence(result, blobs.__getitem__)
    else:
        copied = nested_evidence(result, blobs.__getitem__)
        assert set(copied) == {*parts, *summary.values()}
        assert json.loads(b"".join(copied[key] for key in parts))["states"] == ["one", "two"]
