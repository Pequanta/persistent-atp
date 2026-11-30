"""Opt-in managed receiver acceptance with real formal providers and controlled intake."""
import json
import os
from pathlib import Path

from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from alignment.llm_client import MockLLMClient
from omegaclaw.deployed_refinement import exported_service
from omegaclaw.deployment import main as initialize
from omegaclaw.evidence_report import search_metadata
from omegaclaw.formal_runtime import FormalProviderConfig
from omegaclaw.intake_runtime import IntakeConfig
from omegaclaw.service import OperationService


class ManagedExhaustion(TestCase):
    def test_gnn(self):
        self.exercise('accepted-gnn', 'constructed', 'constructed-best-first-v1', 'ATP_TEST_GNN_URL')

    def test_mcts(self):
        self.exercise('mcts-actor-critic', 'mcts-source-aware', 'puct', 'ATP_TEST_MCTS_URL')

    def exercise(self, backend, deployment, profile, url_variable):
        url = os.environ.get(url_variable)
        if not url:
            self.skipTest(f'set {url_variable} to run live formal acceptance')
        settings = {'PERSISTENT_ATP_FORMAL_URL': url, 'PERSISTENT_ATP_FORMAL_DEPLOYMENT': deployment,
            'PERSISTENT_ATP_FORMAL_PROFILE': profile, 'PERSISTENT_ATP_INTAKE_LEMMA_REUSE': 'disabled',
            'PERSISTENT_ATP_FORMAL_MAX_STEPS': '2'}
        with TemporaryDirectory() as directory, patch.dict(os.environ, settings):
            root = Path(directory)
            existing = os.environ.get('ATP_TEST_FORMAL_BINDING')
            if existing:
                binding = Path(existing)
            else:
                install = root / 'installation'
                self.assertEqual(initialize(['init-binding', '--installation', str(install)]), 0)
                binding = install / 'formal-binding.json'
            pin = json.loads(binding.read_bytes())
            with patch.dict(os.environ, PERSISTENT_ATP_FORMAL_BINDING=str(binding)):
                _managed_cycle(root, backend, deployment, profile, pin)


def _managed_cycle(tmp_path, backend, deployment, profile, pin):
    statement = ('Every nonzero real function satisfying f(x² + y) = f(x)² + f(y) '
                 'for all real x, y is the identity.')
    spec = {'theorem': statement, 'definitions': {'nonzero': 'there exists a with f(a) ≠ 0'},
        'assumptions': [], 'quantifier_domains': {'f': 'ℝ → ℝ', 'x,y,a': 'ℝ'},
        'allowed_background': [], 'targets': ['∀ x, f(x) = x'],
        'verification_policy': {'independent_lean_replay': True}}
    llm = MockLLMClient(responses=[{'lean_name': 'functional_identity', 'lean_type':
        '∀ f : ℝ → ℝ, (∀ x y : ℝ, f (x ^ 2 + y) = (f x) ^ 2 + f y) → (∃ a : ℝ, f a ≠ 0) → ∀ x : ℝ, f x = x',
        'notes': 'All arguments are real.'}, {'verdict': 'aligned', 'relation': 'exact',
        'quantifier_correspondence': 'Universal f, x, y and existential a.',
        'domain_correspondence': 'The function and its arguments range over the reals.',
        'selected_definitions_match': True, 'implication_to_target_explicit': True,
        'universe_assumptions': [], 'typeclass_assumptions': [], 'classical_assumptions': [],
        'constructive_assumptions': [], 'reasoning': 'Both hypotheses imply the pointwise conclusion.'}])
    with patch.object(IntakeConfig, 'llm', return_value=llm):
        _exercise_receiver(tmp_path, backend, deployment, profile, pin, spec)


def _exercise_receiver(tmp_path, backend, deployment, profile, pin, spec):
    service = OperationService(tmp_path / 'receiver', profile=os.getenv('ATP_TEST_RECEIVER_PROFILE', 'reference'),
        formal_config=FormalProviderConfig.from_environment(),
        intake_config=IntakeConfig('DeepSeek', 'leanprover/lean4:v4.10.0-rc1', imports=('Init','Mathlib')))
    def submit(operation, **arguments):
        result = service.submit({'schema_version': 1, 'workspace': 'reference', 'request_id': operation,
            'operation': operation, 'arguments': arguments})
        assert result['transport_status'] == 'ok', result
        return result
    try:
        proof = submit('proof-create', spec=json.dumps(spec))['proof_id']
        cycle = submit('proof-cycle', proof=proof)
        result = submit('proof-export', proof=proof, destination='default')
        raw = service.artifacts.get(result['export_artifact'])
        _, offline = exported_service(raw)
        trace, = search_metadata(offline, proof)
        obs = trace['native_search']
        assert trace['backend'] == backend and trace['deployment_id'] == deployment
        assert trace['environment_hash'] == pin['environment_hash'] and trace['profile'] == profile
        assert cycle['phase'] == 'obstruction-ready'
        assert obs['outcome']['disposition'] == 'budget-exhausted', cycle
        assert obs['outcome']['budget']['consumed_steps'] == 2
        obstruction, = offline.view.list_nodes(proof, 'Obstruction')
        assert obstruction.fields['kind'] == 'resource'
        packet, = offline.view.edges_from(obstruction.node_id, 'HAS_ARTIFACT')
        manifest = json.loads(offline.artifacts.get(offline.view.node(packet.dst_id).fields['report_artifact']))
        assert manifest['native_search']['outcome'] == obs['outcome']
        content = offline.artifacts.get(packet.dst_id).decode()
        assert obs['summary_artifact'] in content
        if backend == 'mcts-actor-critic':
            assert trace['runtime_checkpoint_sha256'] == pin['model']['tactic_model_artifact']
            assert 'no attempts recorded' not in content
            assert obs['outcome']['search']
            summary = json.loads(offline.artifacts.get(obs['summary_artifact']))
            if os.environ.get('ATP_TEST_MCTS_REQUIRE_EVIDENCE') == '1':
                assert summary.get('trial_observations') and summary.get('environment_evidence_hash')
            if summary.get('trial_observations') is not None:
                assert obs['coverage']['provider_coverage'] == summary['trial_observations']['coverage']
                assert obs['coverage']['capture'] == 'complete' and obs['examples']
                assert all(f"Native trial {row['ordinal']}" in content for row in obs['examples'])
            else:
                assert 'individual-tactic-outcomes-unavailable' in content and obs['examples'] == []
            if 'environment_evidence_hash' in summary:
                env = json.loads(offline.artifacts.get(obs['environment_evidence_artifact']))
                assert summary['environment_evidence_hash'] == obs['environment_evidence_artifact']
                assert env['environment_hash'] == pin['environment_hash']
        else:
            assert 'runtime_checkpoint_sha256' not in trace
            assert obs['examples'] and obs['outcome']['trials'] == 2
        if os.environ.get('ATP_TEST_FORMAL_EVIDENCE'):
            dest = Path(os.environ['ATP_TEST_FORMAL_EVIDENCE']) / deployment / proof
            dest.mkdir(parents=True, exist_ok=False)
            (dest / 'export.json').write_bytes(raw)
            (dest / 'research-packet.txt').write_text(content)
            (dest / 'trace.json').write_text(json.dumps(trace, indent=2))
    finally:
        service.close()


if __name__ == '__main__':
    main()
