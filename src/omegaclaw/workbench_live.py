"""Resolve a production receiver profile without creating a task or running a proof."""
from dataclasses import asdict, replace
import os
import time
from types import SimpleNamespace

from commit_gate.canon import content_hash
from .formal_runtime import FormalProviderConfig, FormalWorkflow
from .intake_runtime import IntakeConfig
from .provisioning import formal_binding, installation_lock, publish_once


class ReadinessError(ValueError):
    """Search has not been admitted for this workbench request."""


def resolve_deployment(formal, intake=None):
    receiver = SimpleNamespace(intake=SimpleNamespace(config=intake) if intake else None)
    workflow = FormalWorkflow(receiver, formal)
    client = workflow.client()
    client.timeout = min(client.timeout, 5)
    client.observation_deadline = time.time() + 5
    try:
        selected = workflow.deployment(client)
        workflow.reuse_profile(deployment=selected)
        binding = formal_binding(selected)
        ceiling = selected[2]['profiles'][selected[1]]
        verification = selected[2]['verification']
        effective = replace(formal, deployment_id=selected[0], profile=selected[1],
                            max_steps=min(formal.max_steps, ceiling['max_steps']),
                            wall_clock_ms=min(formal.wall_clock_ms, ceiling['wall_clock_ms']),
                            replay_steps=min(formal.replay_steps, verification['max_steps']),
                            replay_wall_clock_ms=min(formal.replay_wall_clock_ms, verification['wall_clock_ms']))
        return binding, effective
    except (ValueError, RuntimeError, OSError, TypeError, KeyError) as exc:
        raise ReadinessError(f"Formal deployment readiness ({formal.deployment_id or 'default'} / "
                             f"{formal.profile or 'default'}): {exc}") from exc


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
    binding, effective = resolve_deployment(formal, intake)
    values = asdict(effective)
    del values['token'], values['formal_binding_path']
    return {'mode': 'live', 'native_search': True, 'independent_replay': effective.mode == 'real',
            'binding': binding, 'formal': values, 'intake': asdict(intake) if intake else None,
            'intake_identity': intake_identity(intake)}


def restore_live(root, profile):
    from commit_gate.canon import canonical_json
    from .service import OperationService
    values = dict(profile['intake'])
    values['imports'] = tuple(values['imports'])
    intake = IntakeConfig(**values)
    if intake_identity(intake) != profile['intake_identity']:
        raise ReadinessError("Live intake readiness: the configured model or endpoint changed.")
    with installation_lock(root):
        pin = root / 'formal-binding.json'
        publish_once(pin, canonical_json(profile['binding']))
    formal = FormalProviderConfig(**profile['formal'], formal_binding_path=str(pin),
                                  token=os.environ.get('PERSISTENT_ATP_FORMAL_TOKEN') or None)
    try:
        service = OperationService(root / 'receiver', workspace='live', profile='production',
                                   formal_config=formal, intake_config=intake)
    except Exception as exc:
        # Database connection exceptions may contain an operator's private DSN.
        raise ReadinessError(f"Production receiver storage or MORK readiness: {type(exc).__name__}.") from exc
    return service


def check_live(service, profile):
    binding, effective = resolve_deployment(service.formal.config, service.intake.config)
    if (binding != profile['binding'] or any(getattr(effective, name) != profile['formal'][name]
            for name in ('max_steps', 'wall_clock_ms', 'replay_steps', 'replay_wall_clock_ms'))):
        raise ReadinessError("Formal deployment readiness: the saved binding or effective budget changed.")
    try:
        with service.lock:
            service.view.snapshot('__deployment_readiness__')
    except Exception as exc:
        raise ReadinessError(f"MORK projection readiness: {type(exc).__name__}.") from exc
    try:
        service.artifacts.check_ready()
    except Exception as exc:
        raise ReadinessError(f"Artifact database readiness: {type(exc).__name__}.") from exc
