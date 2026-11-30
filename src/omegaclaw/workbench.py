"""Local managed-task interface for the terminal application's background service.

Each host owns its private receiver directory. The coordinator retains
its original task, operation identities and report across host restarts.
"""
from contextlib import ExitStack
import json
from pathlib import Path

from persistent_atp_client.adapters.local import LocalReceiverAdapter

from .frameworks.omega import OmegaAdapter
from .receiver import ReferenceReceiver
from .service import OperationService


class ManagedTaskHost:
    """The durable managed coordinator shared by both local receiver profiles."""

    def __init__(self, root, service):
        self.service = service
        with ExitStack() as opening:
            opening.callback(service.close)
            receiver = ReferenceReceiver(service)
            opening.callback(receiver.close)
            self.adapter = OmegaAdapter(LocalReceiverAdapter(receiver), workspace=service.workspace,
                                        cache_path=root / "omega" / "workflow.json")
            opening.callback(self.adapter.close)
            self._resources = opening.pop_all()

    def close(self):
        self._resources.close()

    def step(self, request_id, request):
        source = "terminal/" + request_id
        tasks = self.adapter.tasks
        identity = tasks.accept(source, request_id, request)
        tasks.tick(identity)
        state = self.adapter.state.snapshot()["tasks"][identity]
        delivery = state.get("delivery")
        if delivery is None:
            return {"phase": state["phase"]}

        # An interrupted handoff can always reread this immutable report.
        if delivery["attempts"] == 0:
            tasks.claim_delivery(source)
        _, _, body = delivery["text"].partition("\n")
        report = json.loads(body)
        if report["task_id"] != identity:
            raise ValueError("coordinator report belongs to another task")
        return {"phase": "reported", "report": report, "receipt": delivery["message_id"]}

    def acknowledge(self, request_id, receipt):
        if not self.adapter.tasks.acknowledge_delivery("terminal/" + request_id, receipt):
            raise ValueError("unknown managed task receipt")

    def retain_export(self, report):
        # The reference receiver already retains self-contained exports on disk.
        pass


class ReferenceTaskHost(ManagedTaskHost):
    @staticmethod
    def profile():
        return {"mode": "reference", "native_search": False, "independent_replay": False}

    def __init__(self, root: Path):
        super().__init__(root, OperationService(root / "receiver"))


class LiveTaskHost(ManagedTaskHost):
    def __init__(self, home, profile):
        from commit_gate.canon import content_hash
        from .workbench_live import restore_live
        root = home / "live" / content_hash(profile)[7:]
        self.export_directory = home / "exports"
        super().__init__(root, restore_live(root, profile))

    def retain_export(self, report):
        from artifacts.hashing import hash_content, is_valid_hash
        from .provisioning import publish_once
        pointer = (report.get("export") or {}).get("export_artifact")
        if pointer is None:
            return
        if not is_valid_hash(pointer):
            raise ValueError("Invalid receiver export reference")
        path = self.export_directory / pointer[7:]
        if path.exists() and hash_content(path.read_bytes()) == pointer:
            return
        with self.service.lock:
            raw = self.service.artifacts.get(pointer)
        if hash_content(raw) != pointer:
            raise ValueError("Receiver export hash mismatch")
        self.export_directory.mkdir(mode=0o700, exist_ok=True)
        publish_once(path, raw)
