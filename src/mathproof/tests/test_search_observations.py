from copy import deepcopy
import json
from pathlib import Path

import pytest
from artifacts.hashing import hash_content
from commit_gate.canon import canonical_json, content_hash
from commit_gate.state import MemoryView
from commit_gate.ops import UpsertNode, AddEdge
from mathproof.search_observations import read_native_search


class Artifacts(dict):
    def put(self, obj):
        raw=canonical_json(obj); ref=hash_content(raw); self[ref]=raw; return ref
    def get(self, ref): return self[ref]


def case(change=None):
    a=Artifacts(); view=MemoryView()
    summary=json.loads((Path(__file__).resolve().parents[3]/'fixtures/native-parent-observations.json').read_bytes())
    request={'run_id':'p1/fr-1','formal_declaration_id':'p1/fd-1','environment_hash':hash_content(b'env')}
    digest=content_hash(request)
    result={'run_id':'p1/fr-1','request_digest':digest,'attempts':1,
        'input_artifact_hash':hash_content(b'input'),'source_artifact_hash':hash_content(b'source'),
        'disposition':'budget-exhausted','termination':{'kind':'step-limit'},
        'artifacts':[{'role':'search-summary','sha256':a.put(summary)}]}
    snapshot={**result,'result':result,'budget':{'admitted_max_steps':144},
        'resolved':{'profile':'constructed-best-first-v1','environment_hash':request['environment_hash']}}
    binding={'request':request,'snapshot':snapshot}
    fields={k:result[k] for k in ('input_artifact_hash','source_artifact_hash')}
    fields.update(environment_hash=request['environment_hash'],provider_attempt=1)
    if change: change(binding,summary,fields)
    # Rebind edited summary for adversarial semantic rather than digest tests.
    result['artifacts'][0]['sha256']=a.put(summary)
    fields.update(provider_result_artifact=a.put(result),provider_binding_artifact=a.put(binding))
    view.add_node('p1/fr-1','FormalRun',fields)
    view.add_edge('SEARCHES','p1/fr-1','p1/fd-1','p1/e-1')
    return view,a


def test_retained_parent_counts_and_context_are_observations():
    v,a=case(); o=read_native_search(v,a,'p1/fr-1')
    assert (o['outcome']['trials'],o['outcome']['executed_transitions'],o['outcome']['lean_errors'],o['outcome']['native_nodes']) == (144,58,86,59)
    assert not o['outcome']['witness_present']
    assert any(e['locals'] for e in o['examples'])
    assert any(s['count'] > 1 and s['commands'] for s in o['repeated_command_sets'])
    assert read_native_search(v,a,'p1/fr-1') == o
    assert o['coverage']['omitted'] > 0


@pytest.mark.parametrize('change',[
    lambda b,s,f:b['request'].update(run_id='other/fr-1'),
    lambda b,s,f:f.update(provider_attempt=2),
    lambda b,s,f:s['report'].update(action_profile='other'),
    lambda b,s,f:s['report'].update(tactic_trials=143),
    lambda b,s,f:s['report']['trials'][0].update(parent=999),
    lambda b,s,f:f.update(source_artifact_hash=hash_content(b'other')),
])
def test_conflicting_bound_observations_fail_closed(change):
    v,a=case(change)
    with pytest.raises(ValueError):read_native_search(v,a,'p1/fr-1')


def test_retained_mcts_exhaustion_preserves_counters_without_inventing_trials():
    fixture = json.loads((Path(__file__).resolve().parents[3] / 'fixtures/native-mcts-exhausted-summary.json').read_bytes())

    def mcts(binding, summary, fields):
        summary.clear()
        summary.update(fixture)
        binding['snapshot']['resolved'].update(backend='mcts-actor-critic', profile='puct')

    view, artifacts = case(mcts)
    observed = read_native_search(view, artifacts, 'p1/fr-1')
    assert observed['outcome']['search'] == fixture['search']
    assert observed['outcome']['timing'] == fixture['timing']
    assert (observed['outcome']['native_nodes'], observed['outcome']['native_edges']) == (38, 35)
    assert observed['coverage']['total'] is None and observed['examples'] == []
    assert 'lean_errors' not in observed['outcome']

    def invalid(binding, summary, fields):
        mcts(binding, summary, fields)
        summary['search'] = {'accepted_edges': -1}

    with pytest.raises(ValueError, match='invalid MCTS search counters'):
        read_native_search(*case(invalid), 'p1/fr-1')


def test_mcts_sample_keeps_provenance_and_accounts_for_receiver_limit():
    from mathproof.search_observations import _mcts_observations
    commands = ['skip', 'intro', 'unknown_tactic']
    rows = [{'ordinal': i, 'command': text, 'command_sha256': hash_content(text.encode()),
             'command_clipped': False, 'outcome': 'rejected' if i == 5 else 'accepted'}
            for i, text in zip([1, 2, 5], commands)]
    block = {'format': 'maths-ai-mcts-trial-observations-v1', 'coverage': {
        'issued_total': 5, 'capture': 'complete', 'included': 3, 'omitted': 2}, 'examples': rows}
    def observe():
        return _mcts_observations({'outcome': 'unsolved', 'trial_observations': block}, {},
                                  {'disposition': 'budget-exhausted', 'termination': {}}, {}, max_examples=2)
    observed = observe()
    assert [row['trial'] for row in observed['examples']] == [1, 5]
    assert observed['coverage']['omitted_by_example_limit'] == 1
    assert observed['coverage']['provider_coverage']['omitted'] == 2
    block['coverage']['capture'] = 'partial'
    assert observe()['coverage']['total'] is None
    block['coverage'].update(issued_total=None, omitted=None)
    assert observe()['coverage']['provider_coverage']['issued_total'] is None
    rows[0]['command'] = 'changed'
    with pytest.raises(ValueError, match='digest'):
        observe()
    rows[0]['command_clipped'] = True
    assert observe()['examples'][0]['command_sha256'] == hash_content(b'skip')
    rows[1]['ordinal'] = 1
    with pytest.raises(ValueError, match='trial example'):
        observe()
