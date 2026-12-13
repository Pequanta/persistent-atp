"""Run the opt-in local policy on the original P01 target, with a binder-only base."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from maths_ai.accepted_gnn.best_first import GnnSearchBudget, search_gnn
from maths_ai.gnn_inference.atp_lean_gnn.native_session import LiveLeanSession
from maths_ai.gnn_inference.atp_lean_gnn.proof_verification import LeanProofVerifier
from maths_ai.tactic_student.local_rewrites import LocalRewritePolicy
from maths_ai.tactic_student.policy import LiveCandidate


class BinderPolicy:
    def predict(self, goal, *, top_k):
        candidates = [LiveCandidate("intros", "intros", -1., ())] if not goal["vars"] else []
        return SimpleNamespace(candidates=candidates, rejected=[])


async def main():
    root = Path(__file__).resolve().parents[2]
    package = root / ".runs/putnam10-1109714-20261208T0523Z/P01/proof-export.json"
    export = json.loads(package.read_bytes())
    target = next(op["fields"]["lean_type"] for event in export["events"] for op in event["ops"]
                  if op.get("op") == "upsert_node" and op["label"] == "FormalDeclaration")
    header = "theorem local_control : " + target
    source = root.parent / "Mathematics-ai-atp/lean_project"
    async with LiveLeanSession(source_root=source, pantograph_root=root / "tmp/repos/Pantograph-formal-v2") as session:
        report = await search_gnn(LocalRewritePolicy(BinderPolicy()), session, header,
                                  LeanProofVerifier(source_root=source), budget=GnnSearchBudget(tactic_trials=12))
    print(report["status"], report.get("error"), report["trials"], report["verifications"])
    assert report["proof_verified"]


if __name__ == "__main__":
    asyncio.run(main())
