"""Hard-stop a provider mid-search, reopen its actual journal and independently replay."""
import asyncio
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]


async def control(directory, restart):
    from maths_ai.accepted_gnn.frontier import Frontier
    from maths_ai.formal.contract import FormalSearchRequest, FormalReplayRequest
    from maths_ai.formal.deployments import DeploymentRegistry
    from maths_ai.formal.frozen_runtime import FrozenRuntime
    from maths_ai.formal.frozen_backend import FrozenFormalBackend
    from maths_ai.formal.service import FormalService
    from maths_ai.formal.tests.test_frozen_native import request
    from maths_ai.gnn_inference.atp_lean_gnn.native_session import HELPER, lean_environment
    from maths_ai.gnn_inference.atp_lean_gnn.retrieval_artifacts import file_hash
    from maths_ai.tactic_student.policy import LiveCandidate

    source = ROOT.parent / "Mathematics-ai-atp/lean_project"
    pantograph = ROOT / "tmp/repos/Pantograph-formal-v2"
    lean, _ = lean_environment(str(source), str(pantograph))
    environment = {"imports": ["Init"], "lean": file_hash(lean), "helper": file_hash(HELPER),
                   "pantograph": file_hash(pantograph / ".lake/build/lib/Pantograph.olean")}

    class Policy:
        def excluding(self, names):
            return self

        def predict(self, goal, *, top_k):
            moves = ["constructor", "skip"] if "∧" in goal["target"]["pp"] else ["trivial"]
            return SimpleNamespace(rejected=[], candidates=[
                LiveCandidate(code, code, -1. - 10*i, ()) for i, code in enumerate(moves)])

    class Runtime(FrozenRuntime):
        def __init__(self):
            self._environment = environment
            self.paths = {"source_root": source, "pantograph_root": pantograph}
            self.imports, self.policy = ("Init",), Policy()

        def environment(self):
            return environment

    runtime = Runtime()

    class LocalWorker:
        # Exercise the production service, admission, frozen search and verification.
        # The in-process transport and policy are controlled for this test.
        supervisor = SimpleNamespace(provenance={"formal_environment": environment,
            "checkpoint_sha256": file_hash(Path(__file__)), "bundle_sha256": file_hash(Path(__file__))})

        def readiness(self):
            return {"ready": True}

        async def run_formal(self, operation, payload, *, timeout_s, **_):
            return await getattr(runtime, operation)({**payload, "timeout_s": timeout_s})

    if not restart:
        save = Frontier.save

        def stop_after_split(self, report, queue, *rest, **options):
            save(self, report, queue, *rest, **options)
            if len(report["nodes"]) == 2 and len(queue) == 2:
                assert len(report["nodes"][1]["goals"]) == 2
                (directory / "signal.json").write_text(json.dumps({"at": time.time()}))
                os._exit(73)
        Frontier.save = stop_after_split

    profile = {"max_steps": 16, "wall_clock_ms": 120000, "backend_settings": {"model_calls": 8}}
    deployment = {"backend": "accepted-gnn", "environment_id": "init-4.10-rc1", "inputs": ["source"],
        "profiles": {"frozen-best-first": profile}, "model": {"bundle_sha256": file_hash(Path(__file__))},
        "verification": {"max_steps": 32, "wall_clock_ms": 30000}}
    registry = DeploymentRegistry.from_dict({"format": "maths-ai-formal-deployments-v1",
        "default": {"deployment_id": "frozen", "profile": "frozen-best-first"}, "deployments": {"frozen": deployment}})
    service = FormalService(registry=registry, state_dir=directory, backends={"accepted-gnn": FrozenFormalBackend(LocalWorker())})
    try:
        env = service.capabilities()["deployments"]["frozen"]["environment_hash"]
        artifact = service.put_artifact(b"import Init\n\ntheorem continued : True \xe2\x88\xa7 True := by\n  exact persistent_atp_pending_proof\n")
        payload = request(env, input={"kind": "source", "artifact_hash": artifact,
            "declaration": "continued", "starting_state": "binders-introduced"},
            budget={"max_steps": 16, "wall_clock_ms": 120000})
        if not restart:
            await service.start(FormalSearchRequest.model_validate(payload))
        async with asyncio.timeout(60):
            while service._tasks:
                await asyncio.sleep(.01)
        record = service.get(payload["run_id"])
        result = record["result"]
        print(record["status"], record["disposition"], record["attempts"], record["budget"], result["termination"])
        assert record["disposition"] == "proved-pending-replay" and record["attempts"] == 1
        assert record["budget"]["consumed_steps"] == 7
        replay = await service.replay(FormalReplayRequest.model_validate({"protocol_version": 2,
            "run_id": record["run_id"], "certificate_hash": result["certificate"]["artifact_hash"],
            **{k: result[k] for k in ("input_artifact_hash", "source_artifact_hash", "environment_hash")},
            "budget": {"max_steps": 32, "wall_clock_ms": 30000}}))
        print("independent replay", replay["status"])
        assert replay["status"] == "verified"
    finally:
        await service.close()


if __name__ == "__main__":
    if len(sys.argv) == 3:
        asyncio.run(control(Path(sys.argv[1]), sys.argv[2] == "restart"))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "TMPDIR": tmp, "MATHS_AI_FROZEN_RECOVERY": "1"}
            cmd = [sys.executable, "-B", __file__, tmp]
            observe = runpy.run_path(str(ROOT / "deploy/provider-runtime.py"))["observe"]
            assert subprocess.run(cmd + ["initial"], env=env, timeout=120).returncode == 73
            before = observe(Path(tmp), frontiers=True)
            subprocess.run(cmd + ["restart"], env=env, check=True, timeout=120)
            after = observe(Path(tmp), frontiers=True)
            signal = json.loads((Path(tmp) / "signal.json").read_text())
            sys.path.insert(0, str(ROOT / "src"))
            from omegaclaw.frontier_qualification import assess_frontier
            checked = assess_frontier(before, after, signal_at=signal["at"])
            print(json.dumps(checked, sort_keys=True))
            if os.environ.get("PERSISTENT_ATP_RESTART_EVIDENCE"):
                out = Path(os.environ["PERSISTENT_ATP_RESTART_EVIDENCE"])
                out.mkdir(parents=True, exist_ok=False)
                for name, value in (("provider-stopped", before), ("provider-after-restart", after),
                                    ("restart-signal", signal), ("restart-check", checked)):
                    (out / (name + ".json")).write_text(json.dumps(value, sort_keys=True) + "\n")
