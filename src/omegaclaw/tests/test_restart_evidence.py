from copy import deepcopy

import pytest

from omegaclaw.restart_evidence import IDENTITY, assess


def interrupted():
    run = {name: 'fixed-' + name for name in IDENTITY}
    run.update(run_id='original/fr-1', consumed_steps=0, status='running')
    attempt = {'run_id': run['run_id'], 'attempt': 1, 'started_at': 1,
        'ended_at': None, 'reserved_steps': 48, 'used_steps': None, 'used_exact': None}
    before = {'runs': [run], 'attempts': [attempt], 'replays': []}
    after = deepcopy(before)
    after['runs'][0].update(status='interrupted', consumed_steps=48)
    after['attempts'][0].update(ended_at=3, used_steps=48, used_exact=0)
    return before, after


def test_original_attempt_and_conservative_charge_survive_interruption():
    before, after = interrupted()
    assert assess(before, after, signal_at=2)['passed']


@pytest.mark.parametrize('change', [
    lambda data: data['runs'][0].update(request_digest='replacement'),
    lambda data: data['attempts'].append({**data['attempts'][0], 'attempt': 2}),
    lambda data: data['attempts'][0].update(used_steps=0),
    lambda data: data['attempts'][0].update(ended_at=1.5),
])
def test_restart_claim_rejects_replacement_undercharging_and_missed_interruption(change):
    before, after = interrupted()
    change(after)
    with pytest.raises(ValueError):
        assess(before, after, signal_at=2)


def _snapshot(body):
    import hashlib
    import json
    raw = json.dumps(body, sort_keys=True, separators=(',', ':')).encode()
    return dict(body=body, digest='sha256:' + hashlib.sha256(raw).hexdigest())


def split():
    before, after = interrupted()
    for observation in (before, after):
        observation['runs'][0].update(input_kind='source', model_json='{}', certificate_hash=None)
    run = before['runs'][0]
    binding = dict(run_id=run['run_id'], attempt=1, model={}, environment=run['environment_hash'],
                   request_digest=run['request_digest'], profile=run['profile_config_hash'], input=run['input_artifact_hash'])
    nodes = [dict(id=0, parent=None, cost=0, depth=0, action=None, goals=['root']),
             dict(id=1, parent=0, cost=1, depth=1, action='constructor', goals=['a','b'])]
    report = dict(nodes=nodes, trials=[dict(parent=0, code='constructor', status='executed')],
                  frontier_size=2, status='running', proof_verified=False, target_sha256='target',
                  reconstruction_steps=0, verification_steps=0, restorations=0, tactic_trials=1, budget={'nodes': 64})
    body = dict(format='frozen-frontier-v1', deadline=10, expand=None, generation=3, binding=binding,
                queue=[[3,1,0,'skip'],[2,2,1,'next']], report=report)
    before['frontiers'] = [_snapshot(body)]
    final = deepcopy(body)
    final.update(generation=6, queue=[])
    final['report']['trials'].append(dict(parent=1, code='next', status='lean_error'))
    final['report'].update(frontier_size=0, restorations=1, tactic_trials=2, reconstruction_steps=1, status='trial_budget')
    after['frontiers'] = [_snapshot(final)]
    after['runs'][0].update(status='finished', consumed_steps=3)
    before['attempts'][0].update(reserved_steps=3)
    after['attempts'][0].update(reserved_steps=3, used_exact=1, used_steps=3, elapsed_ms=120)
    return before, after


@pytest.mark.parametrize('fault', [None, 'digest', 'sibling', 'trial', 'charge', 'pending', 'restart', 'replay'])
def test_checkpoint_continuation_requires_real_queue_and_original_costs(fault):
    from omegaclaw.frontier_qualification import assess_frontier
    before, after = split()
    if not fault:
        checked = assess_frontier(before, after, signal_at=2)
        assert checked['next_trial'] == [1, 'next'] and checked['used_steps'] == 3
        return
    result = after['frontiers'][0]['body']['report']
    if fault == 'digest': after['frontiers'][0]['digest'] = 'changed'
    if fault == 'sibling': result['nodes'][1]['goals'].reverse()
    if fault == 'trial': result['trials'][1]['code'] = 'skip'
    if fault == 'charge': after['attempts'][0]['used_steps'] = 2
    if fault == 'pending': before['frontiers'][0]['body']['report']['trials'][0]['status'] = 'pending'
    if fault == 'restart': result['restorations'] = 0
    if fault == 'replay': result.update(status='solved', proof_verified=True)
    if fault != 'digest':
        for record in (before, after):
            record['frontiers'][0] = _snapshot(record['frontiers'][0]['body'])
    with pytest.raises(ValueError):
        assess_frontier(before, after, signal_at=2)
