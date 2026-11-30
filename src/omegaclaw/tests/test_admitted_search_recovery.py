"""Restart after the search result commits, before the operation advances."""
from copy import deepcopy

import pytest

from omegaclaw.tests.test_formal_v2_receiver import configured, provider, FormalV2Error


@pytest.mark.parametrize('boundary', ['before-release', 'after-release', 'changed-binding', 'changed-lease', 'renewed'])
def test_resume_admitted_search(provider, tmp_path, monkeypatch, boundary):
    deployment, backend, calls, *_ = provider
    backend.stagnate = True
    root = tmp_path / 'receiver'
    service, receiver = configured(root, deployment)
    job, _ = service.jobs.submit({'schema_version': 1, 'workspace': 'reference', 'request_id': 'recover',
        'operation': 'formal-search', 'arguments': {'proof': 'p1'}})
    operation = job['operation_id']
    args = (operation, 'p1', 'p1/c-1', {'max_steps': 5, 'wall_clock_ms': 3000})
    release = service.formal._release

    def interrupt(lease):
        if lease.worker_class == 'formal-atp':
            run = service.view.node(lease.selected_move_id)
            if run and run.fields.get('provider_binding_artifact'):
                if boundary == 'after-release':
                    release(lease)
                raise InterruptedError('stop at lease release')
        return release(lease)

    try:
        with monkeypatch.context() as patch:
            patch.setattr(service.formal, '_release', interrupt)
            with pytest.raises(InterruptedError, match='stop at lease release'):
                service.formal.run(*args)
        saved = service.jobs.formal_state(operation)
        assert saved['phase'] == 'searching'
        lease = saved['search_lease']
        if boundary == 'changed-binding':
            changed = deepcopy(saved)
            # Extra metadata preserves the run and snapshot schema but changes the bound bytes.
            changed['binding']['changed'] = True
            service.jobs.save_formal(operation, changed)
        if boundary == 'changed-lease':
            changed = deepcopy(saved)
            changed['search_lease']['fencing_token'] += 1
            service.jobs.save_formal(operation, changed)
        if boundary == 'renewed':
            renewed = service.store.issue_lease('p1', lease['lease_id'], selected_move_id=lease['selected_move_id'],
                worker_class='formal-atp', actor=lease['actor'])
    finally:
        receiver.close()
        service.close()

    service, receiver = configured(root, deployment)
    try:
        head = service.store.head('p1')
        if boundary.startswith('changed-'):
            with pytest.raises(FormalV2Error, match='binding|lease'):
                service.formal.run(*args)
            assert service.store.head('p1') == head
            active, = service.store.active_leases('p1')
            assert active.fencing_token == lease['fencing_token']
        elif boundary == 'renewed':
            service.formal.run(*args, cancelled=lambda: True)
            active, = service.store.active_leases('p1')
            assert active.fencing_token == renewed.fencing_token
            assert service.store.head('p1') == head
        else:
            result = service.formal.run(*args)
            assert result['phase'] == 'obstruction-ready'
            assert result['mathematical_disposition'] == 'stagnated'
            assert len(result['obstruction_contexts']) == 1
            assert not service.store.active_leases('p1')
            settled = service.store.head('p1')
            assert service.formal.run(*args) == result
            assert service.store.head('p1') == settled
        assert calls.count(('POST', '/formal-search/start')) == 1
        assert backend.replays == 0
    finally:
        receiver.close()
        service.close()
