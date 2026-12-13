"""Q3.3. Use a disposable DB and a real HTTP receiver with a fixture grant."""
import asyncio
import os
from pathlib import Path
from threading import Thread

import pytest

from artifacts.tests._postgres import psycopg
from artifacts.schema import apply_schema
from artifacts.store import ArtifactStore
from omegaclaw.api import serve
from omegaclaw.export import check_export
from omegaclaw.receiver import ReferenceReceiver
from omegaclaw.service import OperationService
from persistent_atp_client import ArtifactRef, AsyncClient
from persistent_atp_client.adapters.http import HTTPReceiverAdapter
from persistent_atp_client.download import MAX_DOWNLOAD, PART_SIZE, digest
from persistent_atp_client.errors import ArtifactUnavailable, HashMismatch, TransientUnavailable

URL = os.environ.get('ARTIFACT_TEST_DB_URL')
EXPORTS = {
    'P07': '40a95ec6940172fddcb5f8a52db6ee47a59aee9d56fd84863022bdf772ea829f',
    'P08': 'e5823e2c5b592a04bf636b9de601c945d0e0b5aa4d9fb2adad8cdc334f4989cd',
}


@pytest.mark.skipif(not URL, reason='requires a disposable PostgreSQL database')
@pytest.mark.parametrize('case', EXPORTS)
def test_bounded_download(tmp_path, monkeypatch, case):
    if 'test' not in psycopg.conninfo.conninfo_to_dict(URL).get('dbname', '').lower():
        pytest.fail('a dedicated test database is required')
    source = os.environ.get('PERSISTENT_ATP_QUALIFICATION_EXPORTS')
    if source:
        content = (Path(source) / case / 'proof-export.json').read_bytes()
        assert digest(content) == 'sha256:' + EXPORTS[case]
    else:
        # CI can run without archived proofs. Exercise a short final part.
        content = bytes(range(256)) * (PART_SIZE // 64) + case.encode()
    apply_schema(URL)
    store = ArtifactStore(URL)
    service = OperationService(tmp_path, artifacts=store)
    receiver = ReferenceReceiver(service)
    token = 'disposable-postgres-range-test'
    server = serve(service, token, receiver=receiver)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        ref = ArtifactRef(store.put(content))
        original = store.read_range
        reads = []
        def bounded(key, start, length):
            assert key == ref.hash and length <= PART_SIZE
            reads.append((start, length))
            return original(key, start, length)
        monkeypatch.setattr(store, 'read_range', bounded)
        monkeypatch.setattr(store, 'get', lambda key: pytest.fail('whole-object fetch'))
        with pytest.raises(ArtifactUnavailable):
            receiver.artifact_response(ref, 'reference', {'part': ['0']})
        assert not reads
        # Test-only grant for an already stored export. No public upload exception.
        with receiver._lock:
            receiver._db.execute('INSERT INTO artifact_grants VALUES (?,?,?)',
                                 (receiver.principal, 'reference', ref.hash))

        class Interrupted(HTTPReceiverAdapter):
            retries = 0
            corrupt = False
            async def _request(self, method, path, body=None):
                result = await super()._request(method, path, body)
                if path.endswith('?part=1'):
                    self.retries += 1
                    if self.retries == 1:
                        raise TransientUnavailable('dropped part')
                    if self.corrupt:
                        value = result['content_base64']
                        result['content_base64'] = ('A' if value[0] != 'A' else 'B') + value[1:]
                return result

        async def exercise():
            adapter = Interrupted(f'http://127.0.0.1:{server.server_port}', token, timeout=20)
            async with AsyncClient(adapter) as client:
                recovered = await client.get_artifact(ref, workspace_id='reference')
                assert recovered == content and adapter.retries == 2
                if source:
                    print(case, len(recovered), digest(recovered), check_export(recovered)['event_hash'])
                assert reads.count((PART_SIZE, PART_SIZE)) == 3  # manifest + two deliveries
                adapter.corrupt = True
                with pytest.raises(HashMismatch):
                    await client.get_artifact(ref, workspace_id='reference')
        asyncio.run(exercise())
        monkeypatch.setattr(store, 'read_range', lambda *_: (MAX_DOWNLOAD + 1, b''))
        with pytest.raises(ValueError, match='download limit'):
            receiver.artifact_response(ref, 'reference', {'parts': ['1']})
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        receiver.close()
        service.close()
        store.close()
