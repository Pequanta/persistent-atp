"""Release workflow wiring selects heavy gates and retains explicit execution evidence."""
from pathlib import Path
import ast
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def test_release_workflow_keeps_live_checks_explicit_and_preserves_failure_evidence():
    text = (ROOT / '.github/workflows/release-acceptance.yml').read_text()
    assert 'workflow_dispatch:' in text
    assert 'persistent-atp-native' in text
    assert 'scripts/release-native-acceptance.sh' in text
    assert 'scripts/release-live-acceptance.sh' in text
    assert 'if: inputs.include_live' in text
    assert 'not-requested' in text
    assert text.count('if: always()') == 2
    assert '--minimum src/artifacts/tests/test_store.py=15' in text
    assert 'persist-credentials: false' in text


def test_release_shell_entrypoints_parse_and_replay_proxy_supports_put():
    scripts = ['release-native-acceptance.sh', 'release-live-acceptance.sh', 'test-container-replay-delivery.sh']
    for script in scripts:
        subprocess.run(['bash', '-n', str(ROOT / 'scripts' / script)], check=True)
    module = ast.parse((ROOT / 'scripts/replay-delivery-proxy.py').read_text())
    assert any(isinstance(node, ast.FunctionDef) and node.name == 'do_PUT' for node in ast.walk(module))


def test_native_gate_uses_provider_identity_for_read_only_lean_checkouts(tmp_path):
    import os
    import shutil
    scripts = tmp_path / 'scripts'
    scripts.mkdir()
    shutil.copyfile(ROOT / 'scripts/release-native-acceptance.sh', scripts / 'release-native-acceptance.sh')
    for name in ('build-containers.sh', 'test-container-mathlib-reuse.sh'):
        (scripts / name).write_text('exit 0\n')
    docker = tmp_path / 'docker'
    docker.write_text('''#!/usr/bin/env bash
set -eu
case "$*" in
  *"provider -c "*)
    [[ "$*" == *"--entrypoint python"* && "$*" == *"native-provider-coverage.json"* ]]
    touch "$PWD/report-prepared" ;;
  *"provider native-test")
    [[ -f "$PWD/report-prepared" && "$*" != *"--user"* && "$*" != *"--entrypoint"* ]]
    touch "$PWD/test-ran" ;;
esac
''')
    docker.chmod(0o755)
    env = {**os.environ, 'PATH': str(tmp_path) + os.pathsep + os.environ['PATH'],
           'PERSISTENT_ATP_PYTHON': 'true', 'PERSISTENT_ATP_DB_PASSWORD': 'fixture',
           'COMPOSE_PROJECT_NAME': 'atp-acceptance-release-fixture'}
    subprocess.run(['bash', str(scripts / 'release-native-acceptance.sh'), str(tmp_path / 'results')],
                   env=env, check=True, timeout=10)
    assert (tmp_path / 'test-ran').is_file()


def test_live_release_collects_and_stops_each_case_before_next_start(tmp_path):
    _run_live_release(tmp_path)


def test_failed_live_case_is_collected_and_stopped_by_exit_trap(tmp_path):
    _run_live_release(tmp_path, fail_case=True)


def test_failed_stop_prevents_starting_next_release_case(tmp_path):
    _run_live_release(tmp_path, fail_stop=True)


def _run_live_release(tmp_path, *, fail_case=False, fail_stop=False):
    import os
    import sys
    scripts = tmp_path / 'scripts'; scripts.mkdir()
    (scripts / 'release-live-acceptance.sh').write_bytes((ROOT / 'scripts/release-live-acceptance.sh').read_bytes())
    driver = '''#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == omega || "$1" == receiver || "$1" == provider ]]; then evidence=$2; else evidence=$1; fi
stage=$(basename "$evidence")
mkdir -p "$evidence"
[[ ! -f "$TRACE/active" ]] || exit 90
printf '%s' "$COMPOSE_PROJECT_NAME" > "$TRACE/active"
printf 'start:%s\\n' "$stage" >> "$TRACE/events"
if [[ "$stage" == replay ]]; then touch "$evidence/fault.override.json"; else touch "$evidence/case.override.json"; fi
if [[ "${FAIL_CASE:-0}" == 1 ]]; then exit 23; fi
'''
    for name in ('test-container-case.sh', 'test-container-replay-delivery.sh', 'test-container-restart.sh'):
        (scripts / name).write_text(driver)
    for name in ('scripts/check-acceptance-policies.py', 'fixtures/proof_probe/truth.json', 'docs/deployment-qualification/bounded-v3.json'):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    binary = tmp_path / 'bin'; binary.mkdir()
    checker = binary / 'checker'
    checker.write_text('''#!/usr/bin/env bash
set -eu
if [[ $1 == scripts/check-acceptance-policies.py ]]; then exec python "$@"; fi
[[ "$1 $2" == "-m omegaclaw.two_round_qualification" ]]
[[ -e "$3/policy.json" && -e "$3/spec.json" && ! -e "$TRACE/active" ]]
touch "$TRACE/checked"
''')
    checker.chmod(0o755)
    (binary / 'python').symlink_to(sys.executable)
    docker = binary / 'docker'
    docker.write_text('''#!/usr/bin/env bash
set -euo pipefail
[[ $(cat "$TRACE/active") == "$COMPOSE_PROJECT_NAME" ]]
if [[ "$*" == *"logs --no-color" ]]; then echo "logs:$COMPOSE_PROJECT_NAME" >> "$TRACE/events"; exit; fi
[[ "$*" == *" down" ]]
echo "down:$COMPOSE_PROJECT_NAME" >> "$TRACE/events"
if [[ "${FAIL_STOP:-0}" == 1 ]]; then exit 24; fi
rm "$TRACE/active"
''')
    docker.chmod(0o755)
    env = {**os.environ, 'PATH': str(binary) + os.pathsep + os.environ['PATH'], 'TRACE': str(tmp_path),
        'PERSISTENT_ATP_PYTHON': str(checker), 'PERSISTENT_ATP_V3_CASE': 'truth',
        'PYTHONPATH': str(ROOT / 'src') + os.pathsep + str(ROOT / 'packages/persistent-atp-client/src'),
        'PERSISTENT_ATP_RELEASE_RUN_ID': 'test', 'DEEPSEEK_API_KEY': 'test-only',
        'FAIL_CASE': str(int(fail_case)), 'FAIL_STOP': str(int(fail_stop))}
    result = subprocess.run(['bash', str(scripts / 'release-live-acceptance.sh'), str(tmp_path / 'evidence')],
        env=env, capture_output=True, text=True, timeout=10)
    events = (tmp_path / 'events').read_text().splitlines()
    if fail_case or fail_stop:
        assert result.returncode == (23 if fail_case else 24), result.stderr
        assert [row for row in events if row.startswith('start:')] == ['start:refinement']
    else:
        assert result.returncode == 0, result.stderr
        assert [row.split(':')[0] for row in events] == ['start', 'logs', 'down'] * 6
        assert (tmp_path / 'checked').exists()
        assert events[::3] == ['start:refinement', 'start:two-round', 'start:replay',
                               'start:omega', 'start:receiver', 'start:provider']
    if not fail_stop: assert not (tmp_path / 'active').exists()
    assert (tmp_path / 'evidence/refinement/final-compose.log').is_file()
    assert (tmp_path / 'evidence/refinement/cleanup.log').is_file()
