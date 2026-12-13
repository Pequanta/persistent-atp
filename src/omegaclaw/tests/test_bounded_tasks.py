import json
from datetime import datetime,timezone,timedelta

import pytest

from omegaclaw.frameworks.omega import OmegaAdapter
from omegaclaw.tests.test_task_workflow import TaskPort,SPEC,finish
from persistent_atp_client import Budget,RefinementPolicy
from persistent_atp_client.codecs import to_dict


class BoundedTaskPort(TaskPort):
    def complete(self,ref,kind):
        if kind!='bounded-refine':return super().complete(ref,kind)
        from dataclasses import replace
        previous=self._operations[ref];proof=previous.proof_id
        self.proofs[proof]['verified']=True
        self.proofs[proof]['revision']+=3
        self._operations[ref]=replace(previous,lifecycle='succeeded',observation_version=1,
            result={'formal_verified':True,'reason':'TARGET_VERIFIED','cycles_used':2,'research_used':1,
                'execution_settled':True,'bounded_usage':{'search':3,'replay':2}})
        self._event(ref,'succeeded',1)


def test_new_bounded_task_uses_one_durable_receiver_workflow(tmp_path):
    port=BoundedTaskPort();adapter=OmegaAdapter(port,workspace='reference',cache_path=tmp_path/'state.json')
    try:
        identity=adapter.tasks.accept('channel','bounded',{'spec':SPEC,'max_cycles':2,'max_research':1,
            'refinement_policy':'bounded-v1'})
        done=finish(adapter,identity)
        assert done['cycles']==2 and done['research']==1,(done['reason'],done['errors'],done.get('cycle_result'))
        assert [r.action.kind for r in port.requests]==['proof-create','bounded-refine','proof-audit','proof-export']
        original=adapter.state.intent(done['steps']['bounded-refinement'])['request']
        assert original['contract_version']=='2.4'
        assert original['deadline']==datetime.fromtimestamp(done['deadline'],timezone.utc).isoformat().replace('+00:00','Z')
        report=json.loads(done['delivery']['text'].split('\n',1)[1])
        assert report['cycle']['bounded_usage']=={'search':3,'replay':2}
    finally:adapter.client.close()


def test_old_task_cache_does_not_silently_gain_refinement_allowances(tmp_path):
    port=BoundedTaskPort();adapter=OmegaAdapter(port,workspace='reference',cache_path=tmp_path/'state.json')
    try:
        identity=adapter.tasks.accept('channel','old',{'spec':SPEC})
        restored=OmegaAdapter(port,workspace='reference',cache_path=adapter.state.path)
        try:
            assert restored.tasks.accept('channel','old',{'spec':SPEC})==identity
            finish(restored,identity)
            assert 'bounded-refine' not in [r.action.kind for r in port.requests]
        finally:restored.client.close()
    finally:adapter.client.close()


def test_opt_in_v2_task_preserves_policy_version_on_the_wire(tmp_path):
    from persistent_atp_client import RefinementPolicyV2
    policy=RefinementPolicyV2(Budget(144,60000),Budget(72,60000),Budget(144,60000),Budget(128,30000),432,384)
    port=BoundedTaskPort();adapter=OmegaAdapter(port,workspace='reference',cache_path=tmp_path/'state.json')
    try:
        identity=adapter.tasks.accept('channel','bounded-v2',{'spec':SPEC,'max_cycles':2,'max_research':1,
            'refinement_policy':'bounded-v2','refinement_budget':to_dict(policy)})
        done=finish(adapter,identity)
        sent=[r for r in port.requests if r.action.kind=='bounded-refine']
        assert len(sent)==1 and sent[0].action.policy==policy
        assert done['cycles']==2 and done['research']==1
    finally:adapter.client.close()


@pytest.mark.parametrize('version', [1, 2, 3])
def test_acceptance_client_preserves_omega_and_sdk_policy(tmp_path, version):
    from omegaclaw.probe_inputs import DEFAULT_POLICY, task_request
    from persistent_atp_client.models import refinement_policy_from_dict
    policy = dict(DEFAULT_POLICY)
    if version == 2:
        policy.update(version=2, max_candidate_ordinals=2)
    if version == 3:
        policy.update(version=3, max_parent_attempts=3, max_research=2,
                      total_search_steps=240, total_replay_steps=320)
    frame = task_request(SPEC, 'reference', policy=policy)
    assert frame['refinement_policy'] == f'bounded-v{version}'
    port = BoundedTaskPort()
    adapter = OmegaAdapter(port, workspace='reference', cache_path=tmp_path/'omega.json')
    try:
        for i, invalid in enumerate([{'refinement_policy': 'bounded-v2' if version == 1 else 'bounded-v1'},
                                     {'max_cycles': 1}, {'max_research': 0}]):
            with pytest.raises(ValueError):
                adapter.tasks.accept('channel', f'invalid-{i}', frame | invalid)
        assert not port.requests
        task = adapter.tasks.accept('channel', 'probe', frame)
        finish(adapter, task)
        sent, = [r for r in port.requests if r.action.kind == 'bounded-refine']
        assert sent.action.policy == refinement_policy_from_dict(policy)
    finally:
        adapter.client.close()
