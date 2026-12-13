"""Two distinct research obligations, controlled model and native Lean replay."""
import json
import pytest

from persistent_atp_client import Budget, RefinementPolicyV3
from persistent_atp_client.codecs import to_dict
from persistent_atp_client.models import refinement_policy_from_dict
from omegaclaw.tests.test_bounded_refinement import (
    AttemptOutcome, CANDIDATE, REVIEW, bounded_case, candidate, provider, run,
)


def configure(case, monkeypatch, *, use_both=True, total=21):
    service, proof, llm, backend, request = case
    policy = RefinementPolicyV3(Budget(1,1000),Budget(5,1000),Budget(5,1000),Budget(5,10000),total,25)
    assert refinement_policy_from_dict(to_dict(policy)) == policy
    request['arguments']['policy'] = json.dumps(to_dict(policy))
    llm.responses.extend([{'candidates':[candidate('True'), candidate('1 = 1')]},
        CANDIDATE | {'lean_name':'second_bridge','lean_type':'1 = 1'}, REVIEW,
        CANDIDATE | {'lean_name':'final_parent'}, REVIEW])
    for index in (2,7):
        for proposal in llm.responses[index]['candidates']:
            proposal['consequences'] = ['Use the identity in the parent.', 'Check the resulting goal in Lean.']
    original = backend.run

    async def search(task, **kwargs):
        name = task.manifest['native_target']['declaration']
        if name == 'parent_retry':
            return AttemptOutcome('step-budget', steps_used=5)
        result = await original(task, **kwargs)
        if name == 'final_parent':
            command = 'exact Eq.mp (congrArg (fun _ : Nat => True) second_bridge) bridge' if use_both else 'exact bridge'
            result.trace['tactic'] = command
            result.certificate['steps'] = [command]
        return result

    monkeypatch.setattr(backend,'run',search)


@pytest.mark.parametrize('use_both',[True, False])
def test_two_rounds_require_actual_use_and_resume(bounded_case,monkeypatch,use_both):
    service, proof, llm, backend, request = bounded_case
    configure(bounded_case,monkeypatch,use_both=use_both)
    checkpoint = service.bounded._checkpoint

    def interrupt(task, **patch):
        state = checkpoint(task, **patch)
        if patch.get('round') == 2:
            raise SystemExit('restart')
        return state

    monkeypatch.setattr(service.bounded, '_checkpoint', interrupt)
    with pytest.raises(SystemExit,match='restart'):
        run(bounded_case)
    assert backend.replays == 1 and len(llm.history) == 7
    monkeypatch.setattr(service.bounded, '_checkpoint', checkpoint)
    result = run(bounded_case)
    assert result['formal_verified'] is use_both, result
    assert result['cycles_used'] == 3 and result['research_used'] == result['research_generations'] == 2
    assert result['candidate_attempts'] == 2 and result['bounded_usage'] == {'search':9,'replay':3}
    assert backend.replays == 3 and len(llm.history) == 12
    first, second = result['rounds']
    assert first['obstruction_id'] != second['obstruction_id']
    assert second['previous_declaration_id'] == first['parent_declaration_id']
    assert 'already tested' in second['selection_exclusions'][0]['reason']
    assert {e.dst_id for e in service.view.edges_from(proof+'/c-1','DEPENDS_ON')} == {
        first['candidate_claim_id'],second['candidate_claim_id']}
    audit = json.loads(service.artifacts.get(result['lemma_use_audit_artifact']))
    assert audit['used'] is use_both and set(audit['lemma_name']) == {'bridge','second_bridge'}
    assert run(bounded_case) == result and backend.replays == 3
    assert service.store.verify_chain(proof) == service.store.head(proof)[0]
    if not use_both:
        # A second coordinator cannot omit the failed audit and promote directly.
        from mathproof.formal_v2_admission import admit_promotion
        claim = proof+'/c-1'
        lease = service.store.issue_lease(proof, proof+'/invalid-promotion', actor='omega-coordinator',
            worker_class='coordinator', selected_move_id=claim)
        try:
            before = service.store.head(proof)
            rejected = admit_promotion(lease,service.gate,claim_id=claim,certificate_id=audit['certificate_id'])
            assert not rejected.accepted and any('lemma-use audit' in r.detail for r in rejected.rejections)
            assert service.store.head(proof) == before
        finally:
            service.store.release_lease(proof,lease.lease_id,fencing_token=lease.fencing_token)
    if use_both:
        from omegaclaw.deployed_refinement import exported_service, parent_use_audit, bounded_audit
        from omegaclaw.refinement_evidence import verified_claim
        raw = service.artifacts.get(service._export(proof,'default')['export_artifact'])
        _, rebuilt = exported_service(raw)
        report = bounded_audit(rebuilt, proof, result)
        assert [row['ordinal'] for row in report['generation_receipts']] == [1,2]
        parent = verified_claim(rebuilt,proof,proof+'/c-1',declaration_id=second['parent_declaration_id'])
        binding_ref = rebuilt.view.node(parent['declaration_id']).fields['lemma_reuse_artifact']
        evidence = parent_use_audit(rebuilt,proof,parent,binding_ref,result['lemma_use_audit_artifact'])
        assert evidence['lemma_name'] == audit['lemma_name']
        from omegaclaw.round_evidence import verified_rounds
        from omegaclaw.tests.test_deployed_refinement import coordinator_report
        from omegaclaw.deployed_refinement import assess_refinement_export
        final, operations = coordinator_report({**result,'execution_settled':True})
        assessment = assess_refinement_export(raw,final,report['policy'],literal_target='True',operations=operations)
        assert len(assessment['candidates']) == 2
        from omegaclaw.evidence_report import classify_export
        classified = classify_export(raw,final,operations=operations)
        assert classified['mathematical_outcome'] == 'verified-refinement', classified['missing_details']
        assert set(classified['dependencies']['declarations']) == {'bridge','second_bridge'}
        report['generation_receipts'][1]['identity_digest'] = 'wrong'
        with pytest.raises(ValueError,match='generation differs'):
            verified_rounds(rebuilt,report,result,'reference')
        assert service.withdraw_dependency(proof,second['candidate_claim_id'],
            expected_revision=service.store.head(proof)[0]).accepted
        assert service.view.node(first['candidate_claim_id']).fields['status'] == 'lean-verified'
        assert service.view.node(proof+'/c-1').fields['status'] == 'tainted'


def test_second_round_respects_protected_allowance(bounded_case,monkeypatch):
    service, proof, llm, backend, request = bounded_case
    configure(bounded_case,monkeypatch,total=12)
    result = run(bounded_case)
    assert result['reason'] == 'PROTECTED_PARENT_ALLOWANCE_REQUIRED'
    assert result['research_generations'] == 1 and len(llm.history) == 7
    assert not result['formal_verified'] and backend.replays == 1


def test_proposal_without_parent_plan_is_not_dispatched(bounded_case,monkeypatch):
    _, _, llm, backend, _ = bounded_case
    configure(bounded_case,monkeypatch)
    llm.responses[2]['candidates'][0]['consequences'] = ['Possibly helpful']
    result = run(bounded_case)
    assert result['reason'] == 'NEW_MATHEMATICAL_PLAN_REQUIRED'
    assert result['candidate_attempts'] == 0 and backend.replays == 0
    assert result['research_generations'] == 1 and len(llm.history) == 3


def test_public_two_round_task_releases_artifacts_and_withdrawal_of_first_lemma(bounded_case,tmp_path,monkeypatch):
    import time
    from omegaclaw.tests.test_formal_v2_receiver import checked_receiver
    from omegaclaw.frameworks.omega import OmegaAdapter
    from persistent_atp_client import ArtifactRef
    from persistent_atp_client.adapters.local import LocalReceiverAdapter
    from omegaclaw.tests.test_task_workflow import SPEC
    service, proof, _, backend, request = bounded_case
    configure(bounded_case,monkeypatch)
    receiver = checked_receiver(service)
    adapter = OmegaAdapter(LocalReceiverAdapter(receiver),workspace='reference',cache_path=tmp_path/'managed.json')
    try:
        args = request['arguments']
        ref = args['expected_theorem_hash']
        adapter.client.put_artifact(service.artifacts.get(ref),workspace_id='reference',
            media_type='application/json',expected_hash=ref)
        task_id = adapter.tasks.accept('channel','two-rounds',{'spec':SPEC,'proof_id':proof,
            'expected_revision':int(args['expected_revision']),'expected_theorem_hash':ref,
            'max_cycles':3,'max_research':2,'timeout_seconds':120,'refinement_policy':'bounded-v3',
            'refinement_budget':json.loads(args['policy'])})
        until = time.monotonic()+45
        while time.monotonic()<until:
            adapter.tasks.tick(task_id)
            task = adapter.state.snapshot()['tasks'][task_id]
            if task['phase']=='delivery':
                break
            time.sleep(.02)
        assert task['phase']=='delivery', task
        final = json.loads(task['delivery']['text'].split('\n',1)[1])
        assert final['formal_verified'] and final['execution_settled'], (final['reason'],final['errors'])
        assert final['cycles_used']==3 and final['research_used']==2 and backend.replays==3
        report = json.loads(adapter.client.get_artifact(ArtifactRef(final['cycle']['bounded_audit_artifact']),
            workspace_id='reference'))
        first, second = report['rounds']
        assert service.withdraw_dependency(proof,first['candidate_claim_id'],
            expected_revision=service.store.head(proof)[0]).accepted
        assert service.view.node(second['candidate_claim_id']).fields['status'] == 'lean-verified'
        assert service.view.node(proof+'/c-1').fields['status'] == 'tainted'
    finally:
        adapter.close()
        receiver.close()


def test_second_response_rejected_once(bounded_case, monkeypatch):
    from omegaclaw.tests.test_response_durability import invalid_reply
    from omegaclaw.research_receipts import REJECTION_CODE, verified_local_settlement
    service, proof, llm, backend, request = bounded_case
    configure(bounded_case,monkeypatch)
    llm.responses[7] = json.dumps(invalid_reply())
    result = run(bounded_case)
    assert result['reason'] == REJECTION_CODE and not result['formal_verified']
    task = result['settlement_evidence']['service_operation_id']
    assert verified_local_settlement(service,task,result)
    assert run(bounded_case) == result
    assert len(llm.history) == 8 and result['research_generations'] == 2 and backend.replays == 1
    assert service.bounded.ledger.owner(proof) is None


def test_first_parent_success_stops_rounds(bounded_case,monkeypatch):
    from omegaclaw.deployed_refinement import exported_service, bounded_audit
    from omegaclaw.round_evidence import verified_rounds
    service, proof, llm, backend, request = bounded_case
    original=backend.run
    configure(bounded_case,monkeypatch)
    monkeypatch.setattr(backend,'run',original)
    result=run(bounded_case)
    assert result['formal_verified'] and result['research_generations'] == 1
    assert len(llm.history)==7 and backend.replays == 2
    _, rebuilt = exported_service(service.artifacts.get(service._export(proof,'default')['export_artifact']))
    report=bounded_audit(rebuilt,proof,result)
    assert verified_rounds(rebuilt,report,result,'reference')['formal_verified']


@pytest.mark.parametrize('early', [False, True])
def test_release_evidence_requires_two_checked_rounds(bounded_case, monkeypatch, early):
    from hashlib import sha256
    from omegaclaw.tests.test_deployed_refinement import coordinator_report
    from omegaclaw.tests.test_production_intake import SPEC
    from omegaclaw.probe_inputs import task_request
    from omegaclaw.evidence_report import classify_export
    from omegaclaw.two_round_qualification import POLICY, assess_two_round, NotExercised

    service, proof, _, backend, request = bounded_case
    original = backend.run
    configure(bounded_case, monkeypatch)
    if early:
        monkeypatch.setattr(backend, 'run', original)
    outcome = run(bounded_case)
    raw = service.artifacts.get(service._export(proof, 'default')['export_artifact'])
    final, operations = coordinator_report({**outcome, 'execution_settled': True})
    policy = json.loads(request['arguments']['policy'])
    frame = {'type': 'user_message', 'seq': 1, 'text': SPEC['theorem'],
             'persistent_atp_task': task_request(SPEC, 'reference', 600, policy=policy)}
    def encode(value):
        return json.dumps(value).encode()
    files = {'input.json': encode(frame), 'operations.json': encode(operations),
             'proof-export.json': raw, 'case.txt': b'truth', 'spec.json': encode(SPEC),
             'policy.json': encode(policy)}
    source = {'sha256': '1'*64, 'files': {'fixtures/proof_probe/truth.json': sha256(files['spec.json']).hexdigest(),
                                          POLICY: sha256(files['policy.json']).hexdigest()}}
    classification = classify_export(raw, final, operations=operations, expected_spec=SPEC,
                                     source={'inventory': source, 'revision': None})
    status = {'formal_verified': True, 'proof_id': proof, 'revision': final['revision'],
              'journal_hash': final['event_hash'], 'literal_target': SPEC['theorem']}
    report = {'passed': True, 'expectation': 'verified-refinement', 'final': final, 'status': status,
              'classification': classification, 'refinement': classification['refinement']}
    files['report.json'] = encode(report)
    if early:
        with pytest.raises(NotExercised):
            assess_two_round(files.__getitem__, source)
        return
    checked = assess_two_round(files.__getitem__, source)
    assert len(set(checked['certificate_ids'])) == 3 and len(checked['research_requests']) == 2
    # A different, internally consistent submission cannot borrow this proof.
    other = policy | {'total_search_steps': policy['total_search_steps'] + 1}
    other_frame = frame | {'persistent_atp_task': task_request(SPEC, 'reference', 600, policy=other)}
    other_source = source | {'files': source['files'] | {POLICY: sha256(encode(other)).hexdigest()}}
    other_report = report | {'classification': classification | {
        'source': {'inventory': other_source, 'revision': None}}}
    changed = files | {'policy.json': encode(other), 'input.json': encode(other_frame),
                       'report.json': encode(other_report)}
    with pytest.raises(ValueError, match='reconstructed export'):
        assess_two_round(changed.__getitem__, other_source)
    for name, value in [('operations.json', b'[]'), ('case.txt', b'other'),
                        ('input.json', encode(frame | {'text':'False'})),
                        ('report.json', encode(report | {'refinement': {}})),
                        ('report.json', encode(report | {'status': status | {'revision': 0}}))]:
        with pytest.raises(ValueError):
            assess_two_round((files | {name: value}).__getitem__, source)
