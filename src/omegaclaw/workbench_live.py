"""Resolve a production receiver profile without creating a task or running a proof."""
from dataclasses import asdict, replace
import os
from types import SimpleNamespace

from commit_gate.canon import content_hash
from .formal_runtime import FormalProviderConfig, FormalWorkflow
from .intake_runtime import IntakeConfig
from .provisioning import formal_binding, installation_lock, publish_once
from .readiness_errors import ReadinessError


def _budgets(search_steps, search_ms, replay_steps, replay_ms):
    return {'search': {'steps': search_steps, 'wall_clock_ms': search_ms},
            'replay': {'steps': replay_steps, 'wall_clock_ms': replay_ms}}


def _resolve(formal, intake):
    receiver = SimpleNamespace(intake=SimpleNamespace(config=intake) if intake else None)
    selected = FormalWorkflow(receiver, formal).check_readiness()
    binding = formal_binding(selected)
    ceiling = selected[2]['profiles'][selected[1]]
    verification = selected[2]['verification']
    effective = replace(formal, deployment_id=selected[0], profile=selected[1],
                        max_steps=min(formal.max_steps, ceiling['max_steps']),
                        wall_clock_ms=min(formal.wall_clock_ms, ceiling['wall_clock_ms']),
                        replay_steps=min(formal.replay_steps, verification['max_steps']),
                        replay_wall_clock_ms=min(formal.replay_wall_clock_ms, verification['wall_clock_ms']))
    budgets = {
        'requested': _budgets(formal.max_steps, formal.wall_clock_ms, formal.replay_steps, formal.replay_wall_clock_ms),
        'provider_max': _budgets(ceiling['max_steps'], ceiling['wall_clock_ms'],
                                 verification['max_steps'], verification['wall_clock_ms']),
        'effective': _budgets(effective.max_steps, effective.wall_clock_ms,
                              effective.replay_steps, effective.replay_wall_clock_ms),
    }
    return binding, effective, budgets


def resolve_deployment(formal, intake=None):
    binding, effective, _ = _resolve(formal, intake)
    return binding, effective


def intake_identity(intake):
    if intake is None:
        raise ReadinessError("Live intake readiness: PERSISTENT_ATP_INTAKE_PROVIDER is required.")
    try:
        client = intake.llm()
    except ValueError as exc:
        raise ReadinessError(f"Live intake readiness: {exc}") from exc
    return content_hash([client.endpoint_url, client.model])


def live_profile():
    try:
        formal = FormalProviderConfig.from_environment()
    except (ValueError, OSError, RuntimeError) as exc:
        raise ReadinessError(f"Formal provider configuration: {exc}") from exc
    intake = IntakeConfig.from_environment()
    binding, effective, budgets = _resolve(formal, intake)
    values = asdict(effective)
    del values['token'], values['formal_binding_path']
    return {'mode': 'live', 'native_search': True, 'independent_replay': effective.mode == 'real',
            'binding': binding, 'budgets': budgets, 'formal': values, 'intake': asdict(intake) if intake else None,
            'intake_identity': intake_identity(intake)}


def restore_live(root, profile):
    from commit_gate.canon import canonical_json
    from .service import OperationService
    values = dict(profile['intake'])
    values['imports'] = tuple(values['imports'])
    intake = IntakeConfig(**values)
    if intake_identity(intake) != profile['intake_identity']:
        raise ReadinessError("Live intake readiness: restore the saved intake model and endpoint.", category='intake-drift')
    with installation_lock(root):
        pin = root / 'formal-binding.json'
        try:
            publish_once(pin, canonical_json(profile['binding']))
        except ValueError as exc:
            raise ReadinessError('Saved formal binding differs from the receiver installation. '
                                 'Restore the original installation.', category='FORMAL_DEPLOYMENT_DRIFT') from exc
    formal = FormalProviderConfig(**profile['formal'], formal_binding_path=str(pin),
                                  token=os.environ.get('PERSISTENT_ATP_FORMAL_TOKEN') or None)
    try:
        service = OperationService(root / 'receiver', workspace='live', profile='production',
                                   formal_config=formal, intake_config=intake)
    except Exception as exc:
        # Database connection exceptions may contain an operator's private DSN.
        raise ReadinessError.storage("Production receiver storage or MORK readiness", exc) from exc
    return service


def check_live(service, profile):
    binding, effective = resolve_deployment(service.formal.config, service.intake.config)
    if (binding != profile['binding'] or any(getattr(effective, name) != profile['formal'][name]
            for name in ('max_steps', 'wall_clock_ms', 'replay_steps', 'replay_wall_clock_ms'))):
        raise ReadinessError("The saved binding or effective budget changed. Restore the saved deployment and limits.",
                             category='FORMAL_DEPLOYMENT_DRIFT')
    try:
        with service.lock:
            service.view.snapshot('__deployment_readiness__')
    except Exception as exc:
        raise ReadinessError.storage("MORK projection readiness", exc) from exc
    try:
        service.artifacts.check_ready()
    except Exception as exc:
        raise ReadinessError.storage("Artifact database readiness", exc) from exc
