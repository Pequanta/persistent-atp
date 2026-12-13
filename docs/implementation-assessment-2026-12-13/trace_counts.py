"""Read local benchmark exports and reproduce the evidence tables in README.md."""
from collections import Counter
import json
from pathlib import Path

from omegaclaw.export import check_export

ROOT = Path(__file__).resolve().parents[2]
BATCH = ROOT / '.runs/putnam10-1109714-20261208T0523Z'


def load(path):
    return json.loads(path.read_bytes())


def managed():
    totals, graph, outcomes, commands = Counter(), Counter(), Counter(), Counter()
    shapes = Counter()
    for case in sorted(BATCH.glob('P[01][0-9]')):
        raw = (case / 'proof-export.json').read_bytes()
        bundle = json.loads(raw)
        audit = check_export(raw)
        assert audit['event_hash'] == load(case / 'offline-check.json')['event_hash']
        totals.update(events=audit['revision'], artifacts=audit['artifact_count'], tasks=1)
        ops = [op for event in bundle['events'] for op in event['ops']]
        graph.update(op['label'] for op in ops if op['op'] == 'upsert_node')
        graph.update(op['rel'] for op in ops if op['op'] == 'add_edge')

        def read(ref):
            return json.loads(bytes.fromhex(bundle['artifacts'][ref]))

        traces, charges = [], []
        for op in ops:
            if op.get('field') != 'provider_result_artifact':
                continue
            result = read(op['value'])
            shapes[(result['disposition'], len(result['states']),
                    len(result['tactic_edges']), len(result['obstructions']))] += 1
            summary, = [a for a in result['artifacts'] if a['role'] == 'search-summary']
            report = read(summary['sha256'])['report']
            trials = report['trials']
            assert len(trials) == report['tactic_trials']
            totals.update(nodes=len(report['nodes']), trials=len(trials), model_calls=report['model_calls'])
            outcomes.update(t['status'] for t in trials)
            commands.update(t['code'] for t in trials if t['status'] == 'lean_error')
            charges.append(result['budget_used']['tactic_steps'])
            traces.append([(t['code'], t['parent'], t['status'], t.get('pending_goals')) for t in trials])
        usage = load(case / 'budget-check.json')['usage']
        assert sum(charges) == usage['search']
        totals.update(parent=charges[0], candidates=sum(charges[1:]), replay=usage['replay'])
        duplicates = [i for i, seq in enumerate(traces[1:], 1) if seq == traces[0]]
        print(case.name, 'search charges in order', charges, 'repeated parent sequences', duplicates,
              'export bytes', len(raw))
    assert totals['tasks'] == 10
    print(totals, graph, shapes, outcomes, commands.most_common(8), sep='\n')


def workbench():
    for variant in ('', '-mcts'):
        directory = ROOT.parent / ('atp-bench/benchmark-traces-2026-12-10' + variant)
        rows = [load(path) for path in sorted(directory.glob('*-evidence.json'))]
        steps = [row['cycle'].get('budget', {}).get('consumed_steps') for row in rows]
        print(directory.name, 'submissions', len(rows), 'reported search charges', steps,
              'research calls', sum(row['research_used'] for row in rows),
              'verified', sum(row['audit']['formal_verified'] for row in rows))


def mcts():
    directory = ROOT.parent / 'atp-bench/benchmark-traces-2026-12-10-mcts'
    if not directory.exists():
        print('Sibling workbench traces unavailable')
        return
    counts = Counter()
    for path in sorted(directory.glob('*-attempt.txt')):
        lines = path.read_text().splitlines()
        if not any(line.startswith('Attempt cost: ') for line in lines):
            continue
        def field(prefix):
            return json.loads(next(line.removeprefix(prefix) for line in lines if line.startswith(prefix)))
        cost = field('Attempt cost: ')
        search = field('Search counters: ')
        execution = field('Diagnostics: ')['execution']
        coverage = field('Sample coverage: ')
        counts.update(searches=1, steps=cost['tactic_steps'], shown=coverage['included'],
                      omitted=coverage['omitted'], attempt_ms=cost['wall_clock_ms'])
        for key in ('accepted_edges', 'rejected_commands', 'resource_limited_commands', 'nodes'):
            counts[key] += int(search.get(key, 0))
        for key in ('original_tactic_calls', 'replay_tactic_calls', 'root_admissions',
                    'replay_attempts', 'replay_conflicts'):
            counts[key] += execution.get(key, 0)
        counts['runs_with_internal_replay'] += int(execution.get('replay_attempts', 0) > 0)
        counts['runs_with_pln_counts'] += int(bool(execution.get('pln_counts')))
    print(counts)


def student():
    root = ROOT.parent / 'Mathematics-ai-atp/runs/tactic-student'
    for subdir in ('initial-putnam', 'student-putnam', 'controls'):
        folder = root / subdir
        if not (folder / 'summary.json').exists():
            continue
        rows = load(folder / 'summary.json')
        print(subdir, len(rows), {k: sum(row[k] for row in rows)
              for k in ('trials', 'accepted', 'verified')})
        if subdir == 'student-putnam':
            counts = Counter(t['code'] for path in folder.glob('??.json')
                             for t in load(path)['trials'] if t['status'] == 'executed')
            print(counts)


if __name__ == '__main__':
    managed()
    workbench()
    mcts()
    student()
