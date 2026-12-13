"""Use the paired provider's controlled test backend and temporary state only."""
import asyncio
import tempfile
from pathlib import Path

from maths_ai.formal.backends import mcts_outcome
from maths_ai.formal.contract import FormalSearchRequest
from maths_ai.formal.results import proof_graph
from maths_ai.formal.service import FormalError
from maths_ai.formal.tests.test_lifecycle_settlement import service_case


async def check(directory, *, stagnation):
    service, backend, request = service_case(directory)
    backend.cleanup_release.set()
    backend.release.set()
    key = request['run_id']
    if stagnation:
        backend.outcome = mcts_outcome({
            'outcome': 'unsolved', 'end_reason': 'stagnation',
            'execution': {'tactic_steps_issued': 2, 'obstruction': {'kind': 'stagnation'}}})
    try:
        async with asyncio.timeout(10):
            await service.start(FormalSearchRequest.model_validate(request))
            if stagnation:
                while service._tasks:
                    await asyncio.sleep(.002)
                print('Stagnation status with no active task', service.get(key)['status'])
                return
            # Observe the interval between durable settlement and the done callback.
            while service.get(key)['status'] != 'finished':
                await asyncio.sleep(0)
            task = service._tasks.get(key)
            print('Published finished, task retained and done', task is not None and task.done())
            try:
                print('Immediate retry', (await service.retry(key))['status'])
            except FormalError as exc:
                print('Immediate retry', exc)
                await asyncio.sleep(0)
                print('Retry after yielding', (await service.retry(key))['status'])
    finally:
        await service.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(check(Path(tmp) / 'retry', stagnation=False))
        asyncio.run(check(Path(tmp) / 'stagnation', stagnation=True))
    try:
        _, states, edges = proof_graph(
            'example/fr-1', 1, {'goal': 'goal', 'command': 'ctor',
                                'subgoals': [{'obligation': [1, 0], 'discharged': True}]},
            input_artifact_hash='sha256:' + 'a' * 64, environment_hash='sha256:' + 'b' * 64)
        print('Shared discharge became', repr(states[-1]['goal_text']), edges[0])
    except ValueError as exc:
        if "shared discharge" not in str(exc):
            raise
        print("Graph rejected unsupported shared discharge", exc)
