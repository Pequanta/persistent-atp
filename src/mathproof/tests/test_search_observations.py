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


def test_mcts_uses_bounded_issued_examples_and_counts_omissions():
    def change(binding, summary, fields):
        summary.clear()
        summary.update(outcome="unsolved", trial_observations={
            "format": "maths-ai-mcts-trial-observations-v1",
            "coverage": {"capture": "partial", "issued_total": 12, "included": 2, "omitted": 10},
            "examples": [{"ordinal": i, "command": "simp", "diagnostic": "x" * 800,
                          "phase": "search", "outcome": "rejected"} for i in (3, 8)]})
        binding["snapshot"]["resolved"].update(backend="mcts-actor-critic", profile="puct")
    view, artifacts = case(change)
    result = read_native_search(view, artifacts, "p1/fr-1", max_examples=1)
    assert result["coverage"]["omitted"] == 11
    assert result["examples"][0]["trial"] == 3
    assert len(result["examples"][0]["diagnostic"]) == 512
    assert read_native_search(view, artifacts, "p1/fr-1", max_examples=0)["examples"] == []


def test_assignment_inspection_is_diagnostic_and_preserves_order():
    from mathproof.search_observations import shared_inspections
    evidence = {"format": "maths-ai-shared-discharge-v1", "producer_attempt": 7, "slot": 1,
                "holes": [], "universe_holes": False, "lean_name": "m.3", "after_steps": 2, "status": "complete"}
    summary = {"replay_steps": [{"obligation": [None, 0], "attempt": 7, "children": [[0], [1]]},
                               {"obligation": [7, 0], "attempt": 8, "children": []}],
               "trace": {"subgoals": [{"subgoals": []}, {"discharged": True, "obligation": [7, 1],
                                                          "inspection": evidence}]}}
    assert shared_inspections(summary) == [evidence]
    for key, value in (("holes", ["x"]), ("after_steps", 3), ("slot", 2)):
        previous, evidence[key] = evidence[key], value
        with pytest.raises(ValueError):
            shared_inspections(summary)
        evidence[key] = previous
    summary["trace"]["subgoals"].reverse()
    with pytest.raises(ValueError):
        shared_inspections(summary)


def test_provider_recovery_steps_are_separate_and_reconciled():
    def recovery(binding, summary, fields):
        summary["report"].update(restorations=1, reconstruction_steps=4, verification_steps=3)
        binding["snapshot"]["result"]["budget_used"] = {"attempt": {"tactic_steps": 151, "tactic_steps_exact": True}}
    outcome = read_native_search(*case(recovery), "p1/fr-1")["outcome"]
    assert outcome["reconstruction_steps"] == 4 and outcome["trials"] == 144

    def incorrect(binding, summary, fields):
        recovery(binding, summary, fields)
        summary["report"]["reconstruction_steps"] = 3
    with pytest.raises(ValueError, match="reconstruction charge"):
        read_native_search(*case(incorrect), "p1/fr-1")
