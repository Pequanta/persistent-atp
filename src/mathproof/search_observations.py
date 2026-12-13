"""Deterministic, observation-only access to an admitted native search summary."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math

from commit_gate.canon import content_hash
from .formal_v2 import without_nulls

FORMAT = 'persistent-atp-native-observations-v1'


def _mcts_observations(summary, identity, result, budget, max_examples):
    """MCTS record_view contains aggregate telemetry and may omit individual metrics."""
    if not isinstance(summary.get('outcome'), str) or 'report' in summary:
        raise ValueError('expected an MCTS search summary')
    outcome = {'disposition': result['disposition'], 'termination': result['termination'],
        'budget': deepcopy(budget), 'provider_outcome': summary['outcome'],
        'end_reason': summary.get('end_reason'), 'witness_present': bool(result.get('certificate'))}
    for key in ('nodes', 'edges'):
        if key in summary:
            if type(summary[key]) is not int or summary[key] < 0:
                raise ValueError(f'invalid MCTS {key} count')
            outcome['native_' + key] = summary[key]
    for key in ('search', 'timing'):
        if key in summary:
            counters = summary[key]
            if not isinstance(counters, dict) or any(type(value) not in (int, float)
                    or value < 0 or (type(value) is float and not math.isfinite(value))
                    for value in counters.values()):
                raise ValueError(f'invalid MCTS {key} counters')
            outcome[key] = counters
    if summary.get("format") == "maths-ai-unrepresentable-trace-v1":
        if result.get("certificate") or result.get("tactic_edges") or summary.get("environment_hash") != identity["environment_hash"]:
            raise ValueError("diagnostic trace cannot carry closure authority")
        outcome["shared_inspections"] = shared_inspections(summary)
    trials = summary.get("trial_observations")
    if trials is not None:
        if not isinstance(trials, dict) or trials.get("format") != "maths-ai-mcts-trial-observations-v1":
            raise ValueError("invalid MCTS trial observations")
        coverage, rows = trials["coverage"], trials["examples"]
        total = coverage["issued_total"]
        if total is not None:
            if (type(total) is not int or not isinstance(rows, list) or total < len(rows)
                    or coverage.get("included") != len(rows) or coverage.get("omitted") != total - len(rows)
                    or any(type(r.get("ordinal")) is not int or not 1 <= r["ordinal"] <= total for r in rows)
                    or len({r["ordinal"] for r in rows}) != len(rows)):
                raise ValueError("inconsistent MCTS trial coverage")
            examples = [{"trial": r["ordinal"], "phase": r["phase"], "occurrence": r.get("source_ref"),
                         "command": r["command"][:512], "outcome": r["outcome"],
                         "diagnostic": (r.get("diagnostic") or "")[:512],
                         "produced_goal_count": r.get("produced_goal_count")}
                        for r in rows[:max_examples]]
            return {**identity, "backend": "mcts-actor-critic", "outcome": outcome,
                    "examples": examples, "coverage": {"included": len(examples), "total": total,
                    "omitted": total - len(examples), "capture": coverage["capture"],
                    "reason": "bounded provider sample, command and diagnostic excerpts"}}
    return {**identity, 'backend': 'mcts-actor-critic', 'outcome': outcome, 'examples': [],
        'coverage': {'included': 0, 'total': None, 'reason': 'individual-tactic-outcomes-unavailable'}}


def read_native_search(view, artifacts, run_id, *, max_examples=6):
    if type(max_examples) is not int or not 0 <= max_examples <= 16:
        raise ValueError('native example limit must be within 0..16')
    def read(ref):
        raw = artifacts.get(ref)
        if len(raw) > 32 * 1024 * 1024 or 'sha256:' + hashlib.sha256(raw).hexdigest() != ref:
            raise ValueError('native search artifact bytes differ from their bound digest')
        return json.loads(raw)
    run = view.node(run_id)
    if run is None or run.label != 'FormalRun': raise ValueError('native observations require a committed run')
    unavailable = {'format': FORMAT, 'run_id': run_id, 'available': False, 'examples': [],
        'coverage': {'included': 0, 'total': None, 'reason': 'summary-unavailable'}}
    binding_ref = run.fields.get('provider_binding_artifact')
    if not binding_ref: return unavailable
    binding = read(binding_ref)
    request, snapshot = binding['request'], binding['snapshot']
    result = snapshot.get('result')
    if result is None: return unavailable
    if (request['run_id'] != run_id or snapshot['run_id'] != run_id or result['run_id'] != run_id
            or content_hash(without_nulls(request)) != snapshot['request_digest']
            or result['request_digest'] != snapshot['request_digest']
            or result['attempts'] != snapshot['attempts']
            or run.fields.get('provider_attempt') != snapshot['attempts']
            or {e.dst_id for e in view.edges_from(run_id, 'SEARCHES')} != {request['formal_declaration_id']}):
        raise ValueError('native summary request, attempt or declaration binding differs')
    for key in ('input_artifact_hash', 'source_artifact_hash'):
        if snapshot[key] != result[key] or run.fields.get(key) != result[key]:
            raise ValueError('native summary input/source binding differs')
    if (snapshot['resolved']['environment_hash'] != request['environment_hash']
            or request['environment_hash'] != run.fields.get('environment_hash')):
        raise ValueError('native summary environment binding differs')
    if read(run.fields['provider_result_artifact']) != result:
        raise ValueError('native summary result differs from committed result')
    matches = [a for a in result.get('artifacts', []) if a.get('role') == 'search-summary']
    if not matches: return unavailable
    if len(matches) != 1: raise ValueError('ambiguous native search summary')
    summary_ref = matches[0]['sha256']; summary = read(summary_ref)
    resolved = snapshot['resolved']
    profile, backend = resolved['profile'], resolved.get('backend')
    for key, value in [('name', backend), ('profile', profile)]:
        for owner in (request.get('backend') or {}, result.get('backend') or {}):
            if key in owner and owner[key] != value:
                raise ValueError('native summary backend or profile binding differs')
    identity = {'format': FORMAT, 'available': True, 'run_id': run_id, 'attempt': snapshot['attempts'],
        'declaration_id': request['formal_declaration_id'], 'binding_artifact': binding_ref,
        'result_artifact': run.fields['provider_result_artifact'], 'summary_artifact': summary_ref,
        'input_artifact_hash': result['input_artifact_hash'], 'source_artifact_hash': result['source_artifact_hash'],
        'environment_hash': request['environment_hash'], 'profile': profile}
    if not isinstance(summary, dict) or not isinstance(summary.get('report', {}), dict):
        raise ValueError('expected an object for the native search summary and report')
    if set(summary) == {"environment_evidence_hash"}:
        return {**identity, "available": False, "examples": [],
                "coverage": {"included": 0, "total": None, "reason": "environment-only"}}
    report = summary.get('report', {})
    for owner in (summary, report):
        for field, value in [('run_id',run_id), ('attempt',snapshot['attempts']), ('attempts',snapshot['attempts'])]:
            if field in owner and owner[field] != value: raise ValueError('native summary redundant identity differs')
    if backend == 'mcts-actor-critic':
        return _mcts_observations(summary, identity, result, snapshot['budget'], max_examples)
    if report.get('action_profile', profile) != profile: raise ValueError('native summary executed profile differs')
    trials, nodes = report.get('trials'), report.get('nodes')
    if not isinstance(trials, list) or not isinstance(nodes, list):
        raise ValueError('native summary lacks complete trial and node arrays')
    if report.get('tactic_trials') != len(trials): raise ValueError('native trial aggregate differs from its observations')
    recovery = {}
    if "restorations" in report:
        fields = ("restorations", "reconstruction_steps", "verification_steps")
        if any(type(report.get(k)) is not int or report[k] < 0 for k in fields):
            raise ValueError("invalid native reconstruction accounting")
        recovery = {k: report[k] for k in fields}
        attempt = result["budget_used"]["attempt"]
        total = len(trials) + recovery["reconstruction_steps"] + recovery["verification_steps"]
        if total > attempt["tactic_steps"] or (attempt["tactic_steps_exact"] and total != attempt["tactic_steps"]):
            raise ValueError("native reconstruction charge differs from settled attempt")
    by_id = {n['id']: n for n in nodes}
    if len(by_id) != len(nodes): raise ValueError('duplicate native occurrence identity')
    examples, families = [], set()
    # Prefer a contextual occurrence and representative errors, then trial order.
    def rank(pair):
        i, row = pair
        if row['parent'] not in by_id: raise ValueError('native trial references an unknown occurrence')
        goals = by_id[row['parent']].get('goals') or []
        exposed = bool(goals and goals[0].get('vars'))
        return (not exposed, row.get('status') != 'lean_error', i)
    for index, trial in sorted(enumerate(trials), key=rank):
        family = str(trial.get('code','')).split(' ',1)[0]
        if family in families: continue
        families.add(family)
        if len(examples) >= max_examples: break
        goals = by_id[trial['parent']].get('goals') or []
        focused = goals[0] if goals else {}
        locals = focused.get('vars') or []
        examples.append({'trial': index, 'occurrence': trial['parent'], 'command': str(trial.get('executed_code',trial.get('code','')))[:512],
            'proposed_command': str(trial.get('code',''))[:512],
            'outcome': trial.get('status'), 'diagnostic': str(trial.get('error',''))[:512],
            'target': str(focused.get('target',{}).get('pp',''))[:2048],
            'locals': [{'index': v.get('contextIndex'), 'name': v.get('userName'),
                'type': str(v.get('type',{}).get('pp',''))[:1024]} for v in locals[:8]],
            'locals_omitted': max(0,len(locals)-8), 'open_goals': trial.get('pending_goals')})
    commands = Counter(tuple(str(c.get('code')) for c in e.get('candidates',[])) for e in report.get('expansions',[]))
    return {**identity,
        'legacy_profile': summary.get('profile') if summary.get('profile') != profile else None,
        'outcome': {'disposition': result['disposition'], 'termination': result['termination'],
            'budget': deepcopy(snapshot['budget']), 'trials': len(trials), **recovery,
            'executed_transitions': sum(t.get('status')=='executed' for t in trials),
            'lean_errors': sum(t.get('status')=='lean_error' for t in trials),
            'trial_outcomes': dict(sorted(Counter(str(t.get('status','unknown')) for t in trials).items())),
            'native_nodes': len(nodes), 'model_calls': report.get('model_calls'),
            'witness_present': bool(report.get('accepted_path'))},
        'examples': examples, 'repeated_command_sets': [{'commands': list(k), 'count': v}
            for k,v in sorted(commands.items(), key=lambda item: (-item[1], item[0])) if v>1][:4],
        'coverage': {'total': len(trials), 'included': len(examples), 'omitted': len(trials)-len(examples),
            'selection': 'contextual occurrence, distinct tactic families, stable trial order',
            'reason': 'bounded-examples; excerpts may be clipped'}}


def shared_inspections(summary):
    """Bind each inspected occurrence to the producer and ordered replay slots."""
    steps = summary.get("replay_steps") or []
    if not steps:
        return []
    by_obligation = {tuple(s["obligation"]): s for s in steps}
    order = {s["attempt"]: index for index, s in enumerate(steps, 1)}
    if len(steps) != len(order) or len(steps) != len(by_obligation):
        raise ValueError("ambiguous replay assignments")
    stack = [((None, 0), summary["trace"])]
    visited, records = set(), []
    while stack:
        key, node = stack.pop()
        if key in visited:
            raise ValueError("duplicate replay occurrence")
        visited.add(key)
        if node.get("discharged") is True:
            record = node.get("inspection")
            if not record:
                continue  # older uninspected trace is diagnostic only
            if (key in by_obligation or key[0] not in order or list(key) != node.get("obligation")
                    or record.get("format") != "maths-ai-shared-discharge-v1"
                    or (record["producer_attempt"], record["slot"]) != key
                    or record.get("holes") != [] or record.get("universe_holes") is not False
                    or record.get("status") != "complete" or not record.get("lean_name")
                    or type(record["after_steps"]) is not int
                    or not order[key[0]] <= record["after_steps"] <= len(steps)):
                raise ValueError("invalid shared discharge inspection")
            records.append(record)
        else:
            step = by_obligation.get(key)
            if not step or len(node["subgoals"]) != len(step["children"]):
                raise ValueError("replay child slots differ from diagnostic trace")
            for child, shape in zip(node["subgoals"], step["children"], strict=True):
                stack.append(((step["attempt"], shape[0]), child))
    if not set(by_obligation) <= visited:
        raise ValueError("unreachable replay obligation")
    return records
