"""Offline compatibility check for the installed acceptance client and Omega."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from persistent_atp_client import ActionRequest, BoundedRefine, Preconditions
from persistent_atp_client.codecs import canonical_json, request_from_json, to_dict
from persistent_atp_client.models import refinement_policy_from_dict
from persistent_atp_client.testing.scripted import ScriptedReceiverPort
from omegaclaw.frameworks.omega import OmegaAdapter
from omegaclaw.probe_inputs import DEFAULT_POLICY, read_json, task_request


def check(adapter, spec, version, policy):
    frame = task_request(spec, 'reference', 600, policy=policy)
    marker = f'bounded-v{version}'
    if frame['refinement_policy'] != marker:
        raise ValueError('acceptance task marker mismatch for ' + marker)
    identity = adapter.tasks.accept('offline', marker, frame)
    admitted = adapter.state.snapshot()['tasks'][identity]['request']
    if admitted != frame:
        raise ValueError('Omega changed the submitted task')
    request = ActionRequest('probe', 'reference',
        BoundedRefine('probe', refinement_policy_from_dict(admitted['refinement_budget'])),
        preconditions=Preconditions(expected_revision=0, expected_theorem_hash='sha256:'+'0'*64),
        deadline=datetime.now(timezone.utc) + timedelta(seconds=600), contract_version='2.4')
    if to_dict(request_from_json(canonical_json(request)).action.policy) != policy:
        raise ValueError('SDK policy round trip changed the budget')
    print(marker, 'passed')


if __name__ == '__main__':
    spec, v3 = [read_json(path)[1] for path in sys.argv[1:]]
    with TemporaryDirectory() as root:
        adapter = OmegaAdapter(ScriptedReceiverPort(), workspace='reference', cache_path=Path(root)/'tasks.json')
        try:
            check(adapter, spec, 1, DEFAULT_POLICY)
            check(adapter, spec, 2, DEFAULT_POLICY | {'version': 2, 'max_candidate_ordinals': 2})
            check(adapter, spec, 3, v3)
        finally:
            adapter.client.close()
