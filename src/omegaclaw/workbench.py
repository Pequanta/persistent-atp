"""Local managed-task interface for the terminal application's background service.

One host owns this private reference receiver directory. The coordinator retains
its original task, operation identities and report across host restarts.
"""
from contextlib import ExitStack
import json
from pathlib import Path

from persistent_atp_client.adapters.local import LocalReceiverAdapter

from .frameworks.omega import OmegaAdapter
from .receiver import ReferenceReceiver
from .service import OperationService


class ReferenceTaskHost:
    """A key-free scripted profile. Only the engine handles proof mutations."""

    @staticmethod
    def profile():
        return {"mode": "reference", "native_search": False, "independent_replay": False}

    def __init__(self, root: Path):
        with ExitStack() as opening:
            service = OperationService(root / "receiver")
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
