import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest

from omegaclaw.provisioning import initialize_receiver, initialize_binding, publish_once


def test_repeated_and_concurrent_initialization_preserves_identity(tmp_path):
    directory, state = tmp_path / 'installation', tmp_path / 'state'
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: initialize_receiver(directory, state), range(8)))
    before = {path.name: path.read_bytes() for path in directory.iterdir()}
    initialize_receiver(directory, state)
    assert before == {path.name: path.read_bytes() for path in directory.iterdir()}
    with pytest.raises(ValueError, match='differs'):
        initialize_receiver(directory, state, profile='production')
    assert before == {path.name: path.read_bytes() for path in directory.iterdir()}


def test_partial_initialization_and_token_drift(tmp_path, monkeypatch):
    directory = tmp_path / 'installation'
    directory.mkdir()
    (directory / '.pending-interrupted').write_bytes(b'incomplete')
    initialize_receiver(directory, tmp_path / 'state')
    token = (directory / 'receiver-token').read_bytes()
    monkeypatch.setenv('PERSISTENT_ATP_OMEGA_TOKEN', 'different-supplied-token-value')
    with pytest.raises(ValueError, match='differs'):
        initialize_receiver(directory, tmp_path / 'state')
    assert (directory / 'receiver-token').read_bytes() == token


def test_publish_never_overwrites_corrupt_or_mismatching_existing_bytes(tmp_path):
    path = tmp_path / 'record'
    publish_once(path, b'original')
    publish_once(path, b'original')
    with pytest.raises(ValueError, match='differs'):
        publish_once(path, b'replacement')
    assert path.read_bytes() == b'original'


def test_binding_validates_existing_files_and_preserves_original_on_drift(tmp_path, monkeypatch):
    # Exercise publication and restart policy; actual native inventory validation
    # is covered by test_reuse_environment and the deployed native acceptance.
    import omegaclaw.reuse_environment as native
    candidate = {'environment': 'original'}
    monkeypatch.setattr(native, 'build_profile', lambda **_: dict(candidate))
    monkeypatch.setattr(native, 'load_profile', lambda path: json.loads(Path(path).read_bytes()))
    monkeypatch.setattr(native, 'binding', lambda profile: {'binding': profile})
    initialize_binding(tmp_path, {})
    original = (tmp_path / 'reuse-environment.json').read_bytes()
    initialize_binding(tmp_path, {})
    candidate['environment'] = 'changed'
    with pytest.raises(ValueError, match='explicit upgrade'):
        initialize_binding(tmp_path, {})
    assert (tmp_path / 'reuse-environment.json').read_bytes() == original


def test_external_search_binding_drift_reuse_and_wrong_selector_fail_before_dispatch(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from dataclasses import replace
    from omegaclaw.formal_runtime import FormalProviderConfig, FormalWorkflow, FormalV2Error
    from omegaclaw.provisioning import pin_formal_binding

    name = 'mcts-source-aware'
    advertised = {'backend': 'mcts-actor-critic', 'environment_id': 'mathlib',
        'environment_hash': 'sha256:' + '1' * 64, 'available': True, 'inputs': ['source'],
        'profiles': {'puct': {}}, 'profile_config_hashes': {'puct': 'sha256:' + '2' * 64},
        'model': {'tactic_model_artifact': 'sha256:' + '3' * 64}}
    caps = {'deployments': {name: advertised}, 'default': {'deployment_id': name, 'profile': 'puct'}}
    intake = SimpleNamespace(config=SimpleNamespace(lemma_reuse='disabled'))
    config = FormalProviderConfig('http://provider', deployment_id=name, profile='puct')
    workflow = FormalWorkflow(SimpleNamespace(intake=intake), config)
    client = workflow.client()
    monkeypatch.setattr(client, 'formal_capabilities', lambda: caps)
    provenance = {'checkpoint_sha256': '4' * 64}
    monkeypatch.setattr(client, '_call', lambda method, path, **kw: {'ready': True, 'provenance': provenance})
    path = tmp_path / 'formal-binding.json'
    with pytest.raises(FormalV2Error) as mismatch:
        pin_formal_binding(tmp_path, workflow.deployment(client))
    assert mismatch.value.code == 'FORMAL_DEPLOYMENT_DRIFT' and not path.exists()
    provenance['checkpoint_sha256'] = '3' * 64
    original = pin_formal_binding(tmp_path, workflow.deployment(client))
    workflow.config = replace(config, formal_binding_path=str(tmp_path / 'formal-binding.json'))
    assert pin_formal_binding(tmp_path, workflow.deployment(client)) == original
    saved = path.read_bytes()
    provenance['checkpoint_sha256'] = '4' * 64
    with pytest.raises(FormalV2Error) as mismatch:
        pin_formal_binding(tmp_path, workflow.deployment(client))
    assert mismatch.value.code == 'FORMAL_DEPLOYMENT_DRIFT' and path.read_bytes() == saved
    provenance['checkpoint_sha256'] = '3' * 64
    intake.config.lemma_reuse = 'simp-prefix'
    with pytest.raises(FormalV2Error, match='reuse is unqualified'):
        workflow.deployment(client)
    intake.config.lemma_reuse = 'disabled'
    for field, alternate in [('backend', 'accepted-gnn'), ('environment_hash', 'sha256:' + '4' * 64),
                             ('profile_config_hashes', {'puct': 'sha256:' + '5' * 64}),
                             ('model', {}), ('available', False)]:
        old = advertised[field]
        advertised[field] = alternate
        with pytest.raises(FormalV2Error):
            workflow.deployment(client)
        advertised[field] = old
    for selector in [replace(config, deployment_id='constructed'), replace(config, profile='missing')]:
        workflow.config = selector
        with pytest.raises(FormalV2Error):
            workflow.deployment(client)
    advertised['environment_id'] = 'changed'
    with pytest.raises(ValueError, match='differs'):
        pin_formal_binding(tmp_path, (name, 'puct', advertised))
    assert json.loads((tmp_path / 'formal-binding.json').read_bytes()) == original
