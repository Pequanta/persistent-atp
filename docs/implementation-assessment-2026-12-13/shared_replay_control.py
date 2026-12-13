"""Native producer, independent replay, then read-only receiver inspection."""
import json
import subprocess
import sys
from copy import deepcopy
import os
from pathlib import Path
from types import SimpleNamespace

GOAL = "∃ n : Nat, n = 0"


async def produce(scope):
    from maths_ai.gnn_inference.tests.test_proof_replay_live import Explorer, combine
    from maths_ai.hybrid_reasoner.hypergraph import ProofHypergraph
    from maths_ai.hybrid_reasoner.proof_replay import build_artifact
    from maths_ai.lean_replay import render_replay, seed_from_text
    explorer = await Explorer.start(scope, GOAL)
    try:
        proof, witness = await explorer.expand(0, "constructor")
        await explorer.expand(proof, "rfl")
        await explorer.expand(witness, "exact 1")
        result = await combine(explorer)
        assert result.is_certified
        spec = render_replay(seed_from_text(goal=GOAL))
        artifact = build_artifact({"expression":spec.expression, "local_names":list(spec.local_names),
            "universe_levels":list(spec.universe_levels), "fingerprint":spec.fingerprint},
            result, {"lean":result.certificate.receipt.lean})
        nodes = {key: SimpleNamespace(goal=explorer.observation(key)) for key in explorer.nodes}
        trace = ProofHypergraph.proof_trace(SimpleNamespace(witness=result.witness, nodes=nodes,
            replay_inspections=result.inspections, is_solved=lambda:result.is_certified))
        return artifact.as_dict(), trace
    finally:
        await explorer.registry.close()


def main():
    from maths_ai.gnn_inference.tests.test_proof_replay_live import scoped
    from maths_ai.hybrid_reasoner.proof_recipes import ReplayArtifact
    from maths_ai.hybrid_reasoner.proof_replay import reverify
    from pantograph_async import PantographEnv
    env = PantographEnv(source_root=Path(os.environ["PANTOGRAPH_TEST_SOURCE_ROOT"]),
        pantograph_repl=Path(os.environ["PANTOGRAPH_TEST_REPL"]), imports=("Mathlib",))
    raw, trace = scoped(env, produce)
    artifact = ReplayArtifact.from_dict(json.loads(json.dumps(raw)))

    async def verify(scope):
        return await reverify(scope, artifact, retire_session=scope._client.aclose, max_tactic_steps=4)

    replay = scoped(env, verify)
    assert replay.is_certified and replay.receipt.proof == artifact.receipt["proof"]
    assert "sorryAx" not in replay.receipt.axioms
    summary = {"trace":trace, "replay_steps":raw["steps"]}
    receiver = Path(__file__).resolve().parents[2]
    check = subprocess.run([receiver/'.venv/bin/python','-B',str(Path(__file__).resolve()), '--inspect'],
        cwd=receiver, env={**os.environ, 'PYTHONPATH':'src:packages/persistent-atp-client/src'},
        input=json.dumps(summary), text=True, capture_output=True)
    if check.returncode:
        raise RuntimeError(check.stderr)
    record = json.loads(check.stdout)
    print(json.dumps({"commands":[item["tactic"] for item in raw["steps"]], "inspection":record,
        "fresh_replay":replay.status,"proof_matches":True,"alterations_rejected":3,"v2_publication":False}))


def inspect(summary):
    from mathproof.search_observations import shared_inspections
    trace = summary["trace"]
    record, = shared_inspections(summary)
    assert record["slot"] == 1 and record["after_steps"] == 2
    assert len(trace["subgoals"]) == 2 and "command" not in trace["subgoals"][1]
    for field, value in (("slot",0), ("after_steps",3), ("holes",["unresolved"])):
        altered = deepcopy(summary)
        altered["trace"]["subgoals"][1]["inspection"][field] = value
        try:
            shared_inspections(altered)
        except ValueError:
            continue
        raise AssertionError("accepted changed " + field)
    print(json.dumps(record))


if __name__ == "__main__":
    if sys.argv[1:] == ["--inspect"]:
        inspect(json.load(sys.stdin))
    else:
        main()
