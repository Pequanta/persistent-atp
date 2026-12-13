"""Terminate one native search process, then continue its queue under fresh Lean."""
import asyncio
from pathlib import Path
from types import SimpleNamespace
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


async def run(path, restart):
    from maths_ai.gnn_inference.atp_lean_gnn.native_session import LiveLeanSession, HELPER, lean_environment
    from maths_ai.gnn_inference.atp_lean_gnn.retrieval_artifacts import file_hash
    from maths_ai.gnn_inference.atp_lean_gnn.proof_verification import LeanProofVerifier
    from maths_ai.accepted_gnn.best_first import GnnSearchBudget, search_gnn
    from maths_ai.accepted_gnn.frontier import Frontier, charged
    from maths_ai.tactic_student.policy import LiveCandidate
    source = ROOT.parent / "Mathematics-ai-atp/lean_project"
    pantograph = ROOT / "tmp/repos/Pantograph-formal-v2"
    lean, _ = lean_environment(str(source), str(pantograph))
    binding = {"run": "two-siblings", "policy": "split-then-trivial-v1",
               "lean": file_hash(lean), "helper": file_hash(HELPER),
               "pantograph": file_hash(pantograph / ".lake/build/lib/Pantograph.olean")}

    class Policy:
        def predict(self, goal, *, top_k):
            split = "∧" in goal["target"]["pp"]
            moves = ["constructor", "skip"] if split else ["trivial"]
            return SimpleNamespace(rejected=[], candidates=[
                LiveCandidate(code, code, -1. - 10 * i, ()) for i, code in enumerate(moves)])

    def checkpoint(report):
        if not restart and len(report["nodes"]) == 2 and report["frontier_size"] == 2:
            assert len(report["nodes"][1]["goals"]) == 2
            os._exit(73)

    with Frontier(path, binding, restore=restart).own() as checkpoint_store:
        async with LiveLeanSession(source_root=source, pantograph_root=pantograph, imports=("Init",)) as session:
            report = await search_gnn(Policy(), session, "theorem continued : True ∧ True",
                LeanProofVerifier(source_root=source, imports=("Init",)), budget=GnnSearchBudget(tactic_trials=8),
                recovery=checkpoint_store, checkpoint=checkpoint)
    print(report["status"], report["accepted_path"], "reconstructed", report["reconstruction_steps"],
          "verification", report["verification_steps"], "charged", charged(report))
    assert report["proof_verified"] and report["restorations"] == 1
    assert report["accepted_path"] == ["constructor", "trivial", "trivial"]
    assert report["reconstruction_steps"] == 1 and charged(report) == 7


if __name__ == "__main__":
    if len(sys.argv) == 3:
        asyncio.run(run(Path(sys.argv[1]), sys.argv[2] == "continue"))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-B", __file__, str(Path(tmp) / "frontier.json")]
            env = {**os.environ, "TMPDIR": tmp}
            assert subprocess.run(cmd + ["initial"], env=env, timeout=90).returncode == 73
            subprocess.run(cmd + ["continue"], env=env, check=True, timeout=90)
