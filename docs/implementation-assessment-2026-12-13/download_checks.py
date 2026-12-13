"""Exercise the loopback API and ordinary client against the historical export bytes."""
import asyncio
from pathlib import Path
from threading import Thread

from omegaclaw.api import serve
from omegaclaw.export import check_export
from persistent_atp_client import AsyncClient, ArtifactRef
from persistent_atp_client.adapters.http import HTTPReceiverAdapter
from persistent_atp_client.download import digest


class Retained:
    async def get_artifact(self, ref, *, workspace_id):
        assert workspace_id == "fixture" and ref.hash == self.address
        return self.content


async def main():
    fixture = Retained()
    token = "local-fixture-only"
    server = serve(None, token, receiver=fixture)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        client = AsyncClient(HTTPReceiverAdapter(f"http://127.0.0.1:{server.server_port}", token))
        batch = Path(__file__).resolve().parents[2] / ".runs/putnam10-1109714-20261208T0523Z"
        for case in ("P07", "P08"):
            fixture.content = (batch / case / "proof-export.json").read_bytes()
            fixture.address = digest(fixture.content)
            data = await client.get_artifact(ArtifactRef(fixture.address), workspace_id="fixture")
            assert data == fixture.content
            print(case, len(data), check_export(data)["event_hash"])
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


if __name__ == "__main__":
    asyncio.run(main())
