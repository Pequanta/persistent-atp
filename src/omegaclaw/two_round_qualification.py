"""Check the additional release case from original managed task evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from .coverage_probe import write_report
from .deployment_manifest import source_identity
from .evidence_report import classify_export
from .probe_inputs import task_request
from .specification import parse_json

POLICY = 'docs/deployment-qualification/bounded-v3.json'


class NotExercised(ValueError):
    """A valid refinement finished before the second research generation."""


def require_two_round(record, source):
    """Check the retained summary after collection independently rebuilt it."""
    def distinct(key, count):
        values = record.get(key)
        return (isinstance(values, list) and len(values) == count
                and all(isinstance(item, str) and item for item in values)
                and len(set(values)) == count)

    files = source['files']
    case = record.get('case', '')
    if (record.get('format') != 'persistent-atp-two-round-v1'
            or record.get('source_sha256') != source['sha256']
            or not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', case)
            or not files.get(f'fixtures/proof_probe/{case}.json')
            or record.get('spec_sha256') != files[f'fixtures/proof_probe/{case}.json']
            or not files.get(POLICY) or record.get('policy_sha256') != files[POLICY]
            or not record.get('proof_id') or type(record.get('revision')) is not int or record['revision'] <= 0
            or any(not re.fullmatch(r'sha256:[0-9a-f]{64}', record.get(key, ''))
                   for key in ('event_hash', 'export_sha256', 'usage_audit_artifact'))
            or (record.get('cycles_used'), record.get('research_used')) != (3, 2)
            or not distinct('claim_ids', 3) or record['claim_ids'][-1] != record['proof_id'] + '/c-1'
            or not distinct('certificate_ids', 3) or not distinct('replay_ids', 3)
            or not distinct('research_requests', 2) or not distinct('research_contexts', 2)):
        raise ValueError('release lacks a checked, source-bound two-round refinement')
    return record


def assess_two_round(read, source):
    """Read original bytes either from an evidence directory or the CI archive."""
    spec_raw, policy_raw = read('spec.json'), read('policy.json')
    spec, policy = parse_json(spec_raw.decode()), parse_json(policy_raw.decode())
    frame, report = json.loads(read('input.json')), json.loads(read('report.json'))
    if (policy.get('version') != 3 or frame != {
            'type': 'user_message', 'seq': 1, 'text': spec['theorem'],
            'persistent_atp_task': task_request(spec, 'reference', 600, policy=policy)}):
        raise ValueError('submitted task differs from the selected v3 inputs')
    final, status = report['final'], report['status']
    if (report.get('passed') is not True or report.get('expectation') != 'verified-refinement'
            or status.get('literal_target') != spec['theorem'] or status.get('formal_verified') is not True
            or status.get('proof_id') != final['proof_id'] or status.get('revision') != final['revision']
            or status.get('journal_hash') != final['event_hash']):
        raise ValueError('acceptance result differs from receiver authority')
    # classify_export checks the journal, target artifact, original operation,
    # selected obstructions, receipts, charges, certificates and use audit.
    classification = classify_export(read('proof-export.json'), final,
        operations=json.loads(read('operations.json')), expected_spec=spec, expected_policy=policy,
        source={'inventory': source, 'revision': None})
    reported = report['classification']
    result = classification.get('refinement')
    if (classification['mathematical_outcome'] != 'verified-refinement' or not result
            or result != report.get('refinement')
            or any(reported.get(k) != v for k, v in classification.items() if k != 'evidence_date')):
        raise ValueError('two-round report differs from the reconstructed export')
    if (final['cycles_used'], final['research_used']) == (2, 1):
        raise NotExercised('valid first-round proof, two-round path not exercised')
    claims = [*result['candidates'], result['parent']]
    receipts = result['research_receipts']
    return require_two_round({
        'format': 'persistent-atp-two-round-v1', 'source_sha256': source['sha256'],
        'case': read('case.txt').decode().strip(),
        'spec_sha256': hashlib.sha256(spec_raw).hexdigest(),
        'policy_sha256': hashlib.sha256(policy_raw).hexdigest(),
        'proof_id': final['proof_id'], 'revision': final['revision'], 'event_hash': final['event_hash'],
        'cycles_used': final['cycles_used'], 'research_used': final['research_used'],
        'claim_ids': [r['claim_id'] for r in claims],
        'certificate_ids': [r['certificate_id'] for r in claims],
        'replay_ids': [r['replay_id'] for r in claims],
        'research_requests': [r['request_id'] for r in receipts],
        'research_contexts': [r['context_digest'] for r in receipts],
        'usage_audit_artifact': result['usage_audit_artifact'],
        'export_sha256': classification['export_sha256'],
    }, source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args(argv)
    try:
        record = assess_two_round(lambda name: (args.directory / name).read_bytes(), source_identity('.'))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        verdict = 'not-exercised' if isinstance(exc, NotExercised) else 'failed'
        write_report(args.directory / 'two-round.json', {'verdict': verdict, 'reason': str(exc)})
        print(f'{verdict} — {exc}')
        return 1
    write_report(args.directory / 'two-round.json', record)
    print('Two-round proof and use audit verified. Live model provenance requires deployment logs.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
