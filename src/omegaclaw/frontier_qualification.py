"""Check continuation of a frozen source attempt from persisted provider snapshots."""
import hashlib
import json

from .restart_evidence import assess


def _body(snapshot):
    body = snapshot['body']
    encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    if (body['format'] != 'frozen-frontier-v1'
            or snapshot['digest'] != 'sha256:' + hashlib.sha256(encoded).hexdigest()):
        raise ValueError('invalid frontier digest or format')
    return body


def _next(body):
    report = body['report']
    tried = {(trial['parent'], trial['code']) for trial in report['trials']}
    reserved = [(parent, item['code']) for _, _, parent, item in body.get('reserved', [])]
    neural = [(parent, code) for _, _, parent, code in sorted(body['queue'])]
    if report['frontier_size'] != len(reserved) + len(neural):
        raise ValueError('queue length differs from checkpoint')
    return next((item for item in reserved + neural if item not in tried), None)


def interrupted_split(observation):
    active = {(a['run_id'], a['attempt']) for a in observation['attempts']
              if a['started_at'] is not None and a['ended_at'] is None}
    for snapshot in observation['frontiers']:
        body = _body(snapshot)
        report, binding = body['report'], body['binding']
        if ((binding['run_id'], binding['attempt']) in active and report['status'] == 'running'
                and not report['proof_verified'] and not report.get('reconstructing')
                and not report.get('uncertain_issue') and body['expand'] is None
                and not any(t['status'] == 'pending' for t in report['trials'])
                and len(report['nodes']) >= 2 and len(report['nodes'][-1]['goals']) >= 2
                and _next(body) is not None):
            return snapshot
    return None


def assess_frontier(before, after, *, signal_at):
    """Use the stopped volume snapshot, since the polling observation can race a trial."""
    result = assess(before, after, signal_at=signal_at)
    original = interrupted_split(before)
    if not original:
        raise ValueError('interruption missed a stable split with a queued action')
    old = _body(original)
    binding = old['binding']
    run_id = binding['run_id']
    run, = [row for row in after['runs'] if row['run_id'] == run_id]
    attempt, = [row for row in after['attempts'] if (row['run_id'], row['attempt']) == (run_id, binding['attempt'])]
    if (run['input_kind'] != 'source' or binding['request_digest'] != run['request_digest']
            or binding['profile'] != run['profile_config_hash'] or binding['input'] != run['input_artifact_hash']
            or binding['environment'] != run['environment_hash'] or binding['model'] != json.loads(run['model_json'])):
        raise ValueError('checkpoint differs from admitted provider input')
    restored, = [s for s in after['frontiers'] if _body(s)['binding'] == binding]
    new = _body(restored)
    first, last = old['report'], new['report']
    rebuilt = last['reconstruction_steps'] - first['reconstruction_steps']
    if (new['generation'] <= old['generation'] or new['deadline'] > old['deadline']
            or attempt['ended_at'] > old['deadline'] or signal_at >= old['deadline']
            or last['target_sha256'] != first['target_sha256'] or last['budget'] != first['budget']
            or last['restorations'] != first['restorations'] + 1 or rebuilt != len(first['nodes']) - 1
            or last['status'] == 'running' or last.get('uncertain_issue')):
        raise ValueError('missing or incompatible frontier restoration')
    def context(node):
        return {k: node[k] for k in ('id', 'parent', 'action', 'cost', 'depth', 'goals')}
    if ([context(n) for n in last['nodes'][:len(first['nodes'])]] != [context(n) for n in first['nodes']]
            or last['trials'][:len(first['trials'])] != first['trials']):
        raise ValueError('reconstructed prefix or ordered siblings differ')
    following = last['trials'][len(first['trials']):]
    if not following or (following[0]['parent'], following[0]['code']) != _next(old):
        raise ValueError('first resumed trial differs from the persisted queue')
    cost = sum(last[key] for key in ('tactic_trials', 'reconstruction_steps', 'verification_steps'))
    if (last['tactic_trials'] != len(last['trials']) or not attempt['used_exact']
            or cost != attempt['used_steps'] or cost > attempt['reserved_steps']):
        raise ValueError('restored native charges differ from reservation')
    if last['status'] == 'solved':
        receipts = [json.loads(row['attestation_json']) for row in after['replays']
                    if row['run_id'] == run_id and row['status'] == 'verified']
        if (not last['proof_verified'] or len(receipts) != 1 or receipts[0]['status'] != 'verified'
                or any(receipts[0][key] != run[key] for key in ('run_id', 'certificate_hash', 'environment_hash',
                                                                'input_artifact_hash', 'source_artifact_hash'))):
            raise ValueError('solved continuation lacks its independent replay')
    elif last['proof_verified'] or run['certificate_hash'] or last['status'] not in {
            'trial_budget', 'node_budget', 'model_call_budget', 'depth_budget', 'frontier_exhausted'}:
        raise ValueError('resumed search did not settle normally')
    return dict(result, frontier_restored=True, before_digest=original['digest'], after_digest=restored['digest'],
                reconstruction_steps=rebuilt, used_steps=cost, attempt=binding['attempt'], run_id=run_id,
                trial_steps=last['tactic_trials'], verification_steps=last['verification_steps'],
                next_trial=list(_next(old)), elapsed_ms=attempt['elapsed_ms'])
