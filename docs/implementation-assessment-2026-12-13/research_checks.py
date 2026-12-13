"""Re-evaluate retained searches. Never modify old exports or credit hypothetical savings."""
import json
from pathlib import Path

from mathproof.search_observations import read_native_search
from omegaclaw.candidate_screen import screen
from omegaclaw.elaboration_screen import identity
from omegaclaw.deployed_refinement import exported_service
from omegaclaw.evidence_report import classify_export

RUNS = Path(__file__).resolve().parents[2] / ".runs"


def attempts(raw):
    bundle, service = exported_service(raw)
    proof = bundle["proof_id"]
    rows = []
    for run in service.view.list_nodes(proof, "FormalRun"):
        observation = read_native_search(service.view, service.artifacts, run.node_id)
        request = json.loads(service.artifacts.get(observation["binding_artifact"]))["request"]
        result = json.loads(service.artifacts.get(observation["result_artifact"]))
        report = json.loads(service.artifacts.get(observation["summary_artifact"]))["report"]
        # Exclude the session-local name. Keep the complete ordered targets and contexts.
        goals = [{k: v for k, v in g.items() if k != "name"} for g in report["nodes"][0]["goals"]]
        assert goals and all(g.get("target") for g in goals)
        controls = {k: request[k] for k in ("environment_hash", "budget", "backend", "search_policy", "model_bundle")}
        manifest = json.loads(service.artifacts.get(result["input_artifact_hash"]))
        rows.append((request, result["budget_used"]["tactic_steps"], goals, controls, identity(manifest)))
    parent, = [r for r in rows if r[0]["claim_id"] == proof + "/c-1"]
    for row in rows:
        if row is parent:
            continue
        initial = {"selected_move_id": parent[0]["formal_declaration_id"]}
        outcome = {"formalization_ready": True, "declaration_id": row[0]["formal_declaration_id"]}
        policy = {"candidate": row[0]["budget"], "initial": parent[0]["budget"]}
        decision = screen(service.view, initial, outcome, policy)
        assert (row[2:4] == parent[2:4]) == (row[3:] == parent[3:])
        yield row[1], decision, row[2:] == parent[2:]


def main():
    batch = RUNS / "putnam10-1109714-20261208T0523Z"
    steps = count = 0
    screened, repeated = [], []
    for case in sorted(batch.glob("P[01][0-9]")):
        for charged, decision, same in attempts((case / "proof-export.json").read_bytes()):
            count += 1
            steps += charged
            if decision:
                screened.append((case.name, charged))
                print(case.name, decision["reason"], decision.get("witness"))
            if same:
                repeated.append((case.name, charged))
    print("Historical candidate searches and charges", count, steps)
    print("Would screen before dispatch", screened)
    print("Matching recorded root and search settings, visible after execution", repeated)
    assert (count, steps) == (10, 3807)
    assert screened == [("P01", 384)]
    assert repeated == [("P08", 384), ("P09", 384)]
    case = RUNS / "putnam-extended-20261207T212018Z/P02"
    report = classify_export((case / "proof-export.json").read_bytes(),
                             json.loads((case / "report.json").read_bytes())["final"])
    print("Extended P02", report["stopped_stage"], report["reuse_supplied"], report["demonstrated_reuse"])
    assert report["stopped_stage"] == "native-search"
    assert report["reuse_supplied"] is True and report["demonstrated_reuse"] is False


if __name__ == "__main__":
    main()
