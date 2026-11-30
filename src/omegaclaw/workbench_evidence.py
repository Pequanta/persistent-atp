"""Read a retained proof export. This module never constructs a writer or receiver."""

import json

from .coverage_probe import stages
from .deployed_refinement import exported_service
from .refinement_evidence import verified_claim


def check_task_origin(request_id, report):
    from .frameworks.tasks import _identity
    if report.get('task_id') != _identity('terminal/' + request_id, request_id):
        raise ValueError('report belongs to a different managed task')


def parent_attempt(service, target):
    run_id = target['run_id']
    if not run_id:
        return {}
    run = service.view.node(run_id).fields
    provider = run.get('provider') or {}
    binding_ref = run.get('provider_binding_artifact')
    if binding_ref:
        binding = json.loads(service.artifacts.get(binding_ref))
        request, snapshot = binding['request'], binding['snapshot']
        if (request['run_id'] != run_id or snapshot['run_id'] != run_id
                or request['claim_id'] != target['claim_id']
                or request['formal_declaration_id'] not in target['declaration_ids']
                or request['input']['artifact_hash'] != run.get('source_artifact_hash')
                or request['environment_hash'] != run.get('environment_hash')
                or snapshot['resolved']['environment_hash'] != request['environment_hash']
                or snapshot['resolved'] != provider.get('resolved') or snapshot['budget'] != provider.get('budget')):
            raise ValueError('provider evidence differs from the recorded parent search')
    return {'run_id': run_id, 'outcome': run.get('status'), 'environment': run.get('environment_hash'),
            'source': run.get('source_artifact_hash'), 'provider': provider.get('resolved', {}),
            'budget': provider.get('budget', {}), 'obstruction': provider.get('termination'),
            'author': run.get('actor'), 'binding': run.get('provider_binding_artifact')}


def inspect_export(raw, final, spec, profile):
    # stages validates the exact original specification, latest parent and report head.
    target = stages(raw, final, expected_spec=spec)['target']
    bundle, service = exported_service(raw)
    attempt = parent_attempt(service, target)
    pin = profile.get('binding', {})
    if attempt and (not profile['native_search'] or any(
            attempt['provider'].get(k) != v for k, v in pin.items() if k != 'format')):
        raise ValueError('parent search differs from the saved provider binding')
    details = {'revision': bundle['head'][0], 'target': target, 'attempt': attempt, 'replays': [
        service.view.node(key).fields.get('status') for key in target['replay_ids']]}
    if target['stopped_stage'] in {None, 'settlement'}:
        if final.get('formal_verified') is not True or len(target['declaration_ids']) != 1:
            raise ValueError('report and latest parent admission disagree')
        proof = verified_claim(service, bundle['proof_id'], target['claim_id'],
                               declaration_id=target['declaration_ids'][0], run_id=target['run_id'],
                               replay_backend=attempt['provider']['backend'])
        if not profile['independent_replay'] or proof['environment_hash'] != pin.get('environment_hash'):
            raise ValueError('parent replay environment differs from the saved profile')
        details['verified'] = proof
    elif final.get('formal_verified') is True:
        raise ValueError('reported verification lacks accepted parent replay evidence')
    return details
