"""Read a retained proof export. This module never constructs a writer or receiver."""
import json

from .coverage_probe import stages
from .deployed_refinement import exported_service
from .refinement_evidence import verified_claim


def parent_attempt(bundle, service, target):
    run_id = target['run_id']
    if not run_id:
        return {}
    run = service.view.node(run_id).fields
    provider = run.get('provider') or {}
    return {'run_id': run_id, 'outcome': run.get('status'), 'environment': run.get('environment_hash'),
            'source': run.get('source_artifact_hash'), 'provider': provider.get('resolved', {}),
            'budget': provider.get('budget', {}), 'obstruction': provider.get('termination'),
            'author': run.get('actor'), 'binding': run.get('provider_binding_artifact')}


def inspect_export(raw, final, spec, profile):
    # stages validates the exact original specification, latest parent and report head.
    target = stages(raw, final, expected_spec=spec)['target']
    bundle, service = exported_service(raw)
    attempt = parent_attempt(bundle, service, target)
    pin = profile.get('binding', {})
    if attempt and (not profile['native_search'] or any(
            attempt['provider'].get(k) != v for k, v in pin.items() if k != 'format')):
        raise ValueError('parent search differs from the saved provider binding')
    details = {'target': target, 'attempt': attempt}
    if target['stopped_stage'] in {None, 'settlement'}:
        if final.get('formal_verified') is not True or len(target['declaration_ids']) != 1:
            raise ValueError('report and latest parent admission disagree')
        proof = verified_claim(service, bundle['proof_id'], target['claim_id'],
                               declaration_id=target['declaration_ids'][0], run_id=target['run_id'])
        if not profile['independent_replay'] or proof['environment_hash'] != pin.get('environment_hash'):
            raise ValueError('parent replay environment differs from the saved profile')
        details['verified'] = proof
    elif final.get('formal_verified') is True:
        raise ValueError('reported verification lacks accepted parent replay evidence')
    return details
