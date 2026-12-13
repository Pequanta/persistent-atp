"""Reconstruct successful version 3 research from a checked journal export."""
import json

from persistent_atp_client.models import refinement_policy_from_dict
from .candidate_screen import screen
from .elaboration_screen import decision
from .fallback_evidence import validate_dispatches, _validate_audit_account
from .lemma_reuse import _artifact, _node, members, validate_export_binding
from .refinement_evidence import budget_evidence, verified_claim
from .research_rounds import choose, counts


def verified_rounds(service, report, outcome, workspace):
    from .deployed_refinement import parent_use_audit, research_provenance
    proof, policy = report['proof_id'], report['policy']
    parent_id = proof + '/c-1'
    refinement_policy_from_dict(policy)
    rounds, steps = report['rounds'], report['steps']
    expected = ['initial'] + [f'{phase}:{ordinal}' for ordinal in range(1, len(rounds)+1)
                              for phase in ('research','formalize','verify','refine')]
    if (report.get('workflow_version') != 3 or not 1 <= len(rounds) <= 2
            or [row['step'] for row in steps] != expected or report['reason'] != 'TARGET_VERIFIED'
            or report.get('research_generations') != len(rounds) or len(report['generation_receipts']) != len(rounds)
            or any(outcome.get(key) != value for key, value in counts(steps).items())
            or outcome.get('rounds') != rounds or outcome.get('parent_result') != steps[-1]['outcome']
            or outcome.get('initial_result') != steps[0]['outcome']):
        raise ValueError('research rounds differ from bounded operations')
    accounting = budget_evidence(policy,steps)
    if not accounting['all_children_settled'] or accounting['usage'] != report['usage']:
        raise ValueError('round charges differ from settled usage')
    validate_dispatches(service, report)
    previous = steps[0]['outcome']
    supplied, verified, receipts = set(), [], []
    for index, item in enumerate(rounds):
        ordinal = index + 1
        research, formalize, verify, refine = steps[1+4*index:5+4*index]
        obstruction = _node(service,item['obstruction_id'],'Obstruction')
        if (item['ordinal'] != ordinal or previous['mathematical_disposition'] not in {'budget-exhausted','stagnated'}
                or obstruction.fields['formal_run_id'] != previous['run_id']
                or item['previous_declaration_id'] != previous.get('declaration_id',previous.get('selected_move_id'))
                or item['obstruction_id'] not in {r['obstruction_id'] for r in previous['obstruction_contexts']}
                or _node(service,previous['run_id'],'FormalRun').fields['status'] != previous['mathematical_disposition']):
            raise ValueError('research did not follow the previous failed obligation')
        selection, exclusions = choose(service, {'proof_id':proof, 'rounds':rounds[:index],
            'obstruction_id':item['obstruction_id'], 'research_result':research['outcome']})
        if not selection or item['selection'] != selection or item['selection_exclusions'] != exclusions:
            raise ValueError('research selection differs from the recorded proposal order')
        hypothesis = _node(service,selection['id'],'SpeculativeHypothesis')
        generation = report['generation_receipts'][index]
        body = json.loads(_artifact(service,hypothesis.fields['result_artifact']))
        receipt = research_provenance(service,body,hypothesis,bounded_report=report,
                                      workspace_id=workspace,step=research['step'])
        brief = body['provenance']['context']['research_brief']
        if (body['obstruction_id'] != obstruction.node_id or body['formal_run_id'] != previous['run_id']
                or body['claim_id'] != parent_id or body['provider'] not in {'DeepSeek','ASIOne'}
                or {row['id'] for row in brief['supplied']} != supplied
                or generation != {'task':report['task_operation_id'], 'ordinal':ordinal,
                    'child':research['child'], 'identity_digest':receipt['context_digest']}):
            raise ValueError('research generation differs from its obligation or supplied lemmas')
        receipts.append(receipt)
        claim = item['candidate_claim_id']
        args = refine['request']['arguments']
        if (claim in supplied or {e.dst_id for e in service.view.edges_from(hypothesis.node_id,'PROMOTED_TO')} != {claim}
                or formalize['request']['arguments']['hypothesis'] != hypothesis.node_id
                or formalize['outcome']['claim_id'] != claim or verify['request']['arguments']['claim'] != claim
                or args['lemma'] != claim or args['previous_declaration'] != item['previous_declaration_id']):
            raise ValueError('selected claim differs from search or parent dispatch')
        initial = steps[0]['outcome']
        elaboration = item['candidate_screen']['elaboration']
        rule = (decision(service, initial, formalize['outcome'], policy, elaboration) if elaboration is not None
                else screen(service.view, initial, formalize['outcome'], policy))
        if rule or item['candidate_screen']['decision'] is not None:
            raise ValueError('search dispatched after candidate screen refusal')
        verified.append(verified_claim(service,proof,claim,run_id=verify['outcome']['run_id'],
                                       declaration_id=formalize['outcome']['declaration_id']))
        supplied.add(claim)
        previous = refine['outcome']
        declaration = _node(service,item['parent_declaration_id'],'FormalDeclaration')
        binding_ref = declaration.fields['lemma_reuse_artifact']
        binding = json.loads(_artifact(service,binding_ref))
        validate_export_binding(service,binding)
        if (previous['declaration_id'] != declaration.node_id or previous['run_id'] != item['parent_run_id']
                or previous['mathematical_disposition'] != item['disposition']
                or {entry['claim_id'] for entry in members(binding)} != supplied):
            raise ValueError('parent did not receive the selected lemma set')
    parent = verified_claim(service,proof,parent_id,run_id=previous['run_id'],declaration_id=declaration.node_id)
    audit = outcome['lemma_use_audit_artifact']
    account = _validate_audit_account(service,report,steps[-1])
    if account['status'] != 'completed' or account['receipt']['verdict'] != 'used':
        raise ValueError('research has no successful parent audit')
    parent_use_audit(service,proof,parent,binding_ref,audit)
    return {'mathematical_outcome':'verified-refinement', 'formal_verified':True,
            'execution_settled':True, 'candidates':verified, 'parent':parent,
            'research_receipts':receipts, 'accounting':accounting, 'usage_audit_artifact':audit,
            'live_model_execution':'requires deployment provenance'}
