"""Exercise only ephemeral journals. No service, credentials, or external writes."""
from copy import deepcopy
import json
from pathlib import Path

from commit_gate.gate import CommitGate
from commit_gate.ops import AddEdge, SetField, UpsertNode
from commit_gate.proposal import Proposal
from commit_gate.state import MemoryView
from commit_gate.store import JournalStore
from omegaclaw.export import check_export

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / '.runs/putnam10-1109714-20261208T0523Z/P02/proof-export.json'
OTHER_HASH = 'sha256:' + 'a' * 64


class ReadOnlyArtifacts:
    def __init__(self, data):
        self.data = data

    def get(self, key):
        return bytes.fromhex(self.data[key])

    def exists(self, key):
        return key in self.data


def submit(gate, store, proof, worker, ops):
    revision = store.head(proof)[0]
    lease = f'check-{revision}'
    token = store.acquire_lease(proof, lease, actor='check', worker_class=worker)
    return gate.commit(Proposal(proof, 'check', worker, tuple(ops), base_revision=revision,
                                lease_id=lease, fencing_token=token))


def state_checks():
    def check(name, *batches):
        store = JournalStore()
        gate = CommitGate(MemoryView(), store)
        for ops in batches:
            result = submit(gate, store, 'p', 'formal-atp', ops)
            if not result.accepted:
                break
        print(name, 'accepted' if result.accepted else result.rejections)
        store.close()

    def tactic(**changes):
        fields = {'executor_result': 'lean-accepted', 'tactic_label': 'intro', 'subgoal_count': 0}
        return UpsertNode('TacticApplication', 'p/t', {**fields, **changes})

    def child(target, edge):
        return AddEdge('FORMAL_REQUIRES', 'p/t', target, edge, {'child_index': 0})

    source, y, z = [UpsertNode('FormalState', key, {'status': 'open'}) for key in ('p/s','p/y','p/z')]
    link = AddEdge('HAS_TACTIC', 'p/s', 'p/t', 'p/e')
    check('score only', [UpsertNode('FormalState', 'p/s',
                                    {'status': 'lean-verified', 'gnn_tactic_prior': 0.9})])
    check('rejected tactic marked closed', [tactic(executor_result='lean-rejected',
                                                   status='closed', diagnostic_artifact=OTHER_HASH)])
    check('different closure target', [source, y, tactic(), link,
                                      AddEdge('CLOSES_STATE', 'p/t', 'p/y', 'p/e2')])
    check('different produced IDs', [source, y, z, tactic(subgoal_count=1, produced_goal_ids=['p/y']),
                                     link, child('p/z', 'p/e2')])
    check('second child at index zero', [source, y, z, tactic(subgoal_count=1),
                                         link, child('p/y', 'p/e2')],
          [tactic(subgoal_count=1), child('p/z', 'p/e3')])
    check('change state hash', [UpsertNode('FormalState', 'p/s',
                                           {'status': 'open', 'exact_state_hash': OTHER_HASH})],
          [SetField('FormalState', 'p/s', 'exact_state_hash', 'sha256:' + 'b' * 64, prior=OTHER_HASH)])
    check('boolean arity', [source, tactic(subgoal_count=False), link,
                            AddEdge('CLOSES_STATE', 'p/t', 'p/s', 'p/e3')])
    check('ordinary missing child control', [source, tactic(subgoal_count=1), link])


def replay(bundle, case):
    events = deepcopy(bundle['events'])
    alignment = events[3]['ops'][0]
    assert alignment['label'] == 'Alignment'
    if case in ('statement_hash', 'source_hash'):
        alignment['fields'][case] = OTHER_HASH
    elif case == 'missing report':
        del alignment['fields']['report_artifact']
    elif case == 'different claim text':
        events[0]['ops'][1]['fields']['claim_text'] = 'For every integer n, n < n.'
    elif case == 'missing closure edges':
        events[6]['ops'] = [op for op in events[6]['ops'] if op.get('rel') != 'CLOSES_STATE']
    elif case == 'missing produced IDs':
        for op in events[6]['ops']:
            if op.get('label') == 'TacticApplication' and op['fields']['subgoal_count']:
                op['fields']['produced_goal_ids'] = []
    elif case == 'sorry control':
        events[7]['ops'][0]['fields']['sorry_detected'] = True

    store = JournalStore()
    gate = CommitGate(MemoryView(), store, artifacts=ReadOnlyArtifacts(bundle['artifacts']))
    proof = bundle['proof_id']
    for event in events:
        p = Proposal.from_dict(event)
        holder = dict(actor=p.actor, worker_class=p.worker_class)
        if p.selected_move_id:
            token = store.issue_lease(proof, p.lease_id, selected_move_id=p.selected_move_id,
                                      **holder).fencing_token
        else:
            token = store.acquire_lease(proof, p.lease_id, **holder)
        assert token == p.fencing_token
        result = gate.commit(p)
        if not result.accepted:
            break
        store.release_lease(proof, p.lease_id, fencing_token=token)
    else:
        if case == 'add dependency after promotion':
            candidate = proof + '/c-2'
            result = submit(gate, store, proof, 'llm-research', [
                UpsertNode('Claim', candidate, {'claim_text': 'unverified', 'status': 'conjectural'}),
                AddEdge('DEPENDS_ON', proof + '/c-1', candidate, proof + '/dependency')])
        elif case == 'change alignment after promotion':
            result = submit(gate, store, proof, 'alignment-reviewer', [
                SetField('Alignment', alignment['id'], 'statement_hash', OTHER_HASH,
                         prior=alignment['fields']['statement_hash'])])
        if case == 'original':
            assert list(store.head(proof)) == bundle['head']
    print(case, 'revision', store.head(proof)[0], 'accepted' if result.accepted else result.rejections)
    store.close()


if __name__ == '__main__':
    state_checks()
    if EVIDENCE.exists():
        raw = EVIDENCE.read_bytes()
        check_export(raw)
        evidence = json.loads(raw)
        for variant in ('original', 'statement_hash', 'source_hash', 'missing report',
                        'different claim text', 'missing closure edges', 'missing produced IDs',
                        'add dependency after promotion', 'change alignment after promotion',
                        'sorry control'):
            replay(evidence, variant)
    else:
        print('P02 export unavailable, skipped historical cases')
