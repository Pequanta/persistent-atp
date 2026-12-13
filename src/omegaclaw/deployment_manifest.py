"""Validate installation inputs without granting proof or readiness authority."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import re
from pathlib import Path
import sys
import tempfile
import urllib.request

from jsonschema import Draft202012Validator

from . import provider_inventory

SCHEMA = Path(__file__).parent / "config/deployment-manifest.schema.json"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_identity(root):
    """Identify image input bytes without reading credentials or Git metadata."""
    root = Path(root).resolve()
    directories = ('src', 'mork', 'neo4j_adapter', 'schemas', 'deploy',
        'packages/persistent-atp-client', 'patches/mathematics-ai-atp',
        'examples/formal_v2', 'fixtures/proof_probe', 'fixtures/formal_v2', 'scripts', '.github/workflows')
    names = ('README.md', 'pyproject.toml', 'uv.lock', '.dockerignore', 'compose.yaml',
        'compose.full.yaml', 'compose.mcts.yaml', 'docs/deployment-qualification/bounded-v3.json',
        'fixtures/native-mcts-exhausted-summary.json',
        'fixtures/native-parent-observations.json', 'scripts/build-native-runtime.py', 'scripts/required-tests.py')
    candidates = [root / name for name in names]
    candidates.extend(path for name in directories for path in (root / name).rglob('*'))
    files = {}
    for path in candidates:
        relative = path.relative_to(root)
        if (not path.is_file() or path.suffix == '.pyc'
                or any(part in {'.git', '.env', '.venv', '__pycache__', '.pytest_cache', '.runs', 'build', 'dist'}
                    or part.endswith('.egg-info') for part in relative.parts)):
            continue
        files[str(relative)] = sha256(path)
    raw = json.dumps(files, sort_keys=True, separators=(',', ':')).encode()
    return {'format': 'persistent-atp-image-source-v1', 'scope': 'build-and-release-inputs-v1',
        'sha256': hashlib.sha256(raw).hexdigest(), 'files': files}


IMAGE_TAGS = {role: 'persistent-atp/' + role + ':local' for role in (
    'native-assets', 'receiver', 'provider', 'receiver-production', 'acceptance', 'omega')}


PROVIDER_IMAGES = {'native-assets', 'provider', 'receiver-production'}


def require_image_sources(record, source):
    """Check retained image IDs and full inventories, never tag names alone."""
    files = source.get('files')
    if (source.get('format') != 'persistent-atp-image-source-v1' or source.get('scope') != 'build-and-release-inputs-v1'
            or not isinstance(files, dict) or not files
            or hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest() != source.get('sha256')
            or record.get('format') != 'persistent-atp-built-image-sources-v1'
            or record.get('passed') is not True or record.get('source') != source
            or set(record.get('images', {})) != set(IMAGE_TAGS)):
        raise ValueError('built-image source evidence is missing or inconsistent')
    expected = files.get(provider_inventory.INVENTORY)
    if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
        raise ValueError('source lacks the effective provider inventory')
    for role, tag in IMAGE_TAGS.items():
        image = record['images'][role]
        if (image.get('tag') != tag or not re.fullmatch(r'sha256:[0-9a-f]{64}', image.get('image_id', ''))
                or image.get('source') != source
                or (role in PROVIDER_IMAGES and image.get('provider_sha256') != expected)):
            raise ValueError('built image differs from checkout source inventory: ' + role)
    return record


def verify_image_sources(root, *, execute=subprocess.check_output):
    """Inspect immutable local IDs and read each actual image's build inventory."""
    source = source_identity(root)
    record = {'format': 'persistent-atp-built-image-sources-v1', 'passed': False, 'source': source, 'images': {}}
    for role, tag in IMAGE_TAGS.items():
        inspected = json.loads(execute(['docker', 'image', 'inspect', tag], timeout=30))
        if len(inspected) != 1 or not re.fullmatch(r'sha256:[0-9a-f]{64}', inspected[0].get('Id', '')):
            raise ValueError('image inspection lacks a unique immutable ID: ' + tag)
        identity = inspected[0]['Id']
        raw = execute(['docker', 'run', '--rm', '--network', 'none', '--read-only', '--entrypoint', 'cat',
            identity, '/opt/atp/runtime-source.json'], timeout=30)
        record['images'][role] = {'tag': tag, 'image_id': identity, 'source': json.loads(raw)}
        if role in PROVIDER_IMAGES:
            # Run checkout-owned measurement code by immutable image ID. No
            # image-provided Python modules, package imports or network access.
            raw = execute(['docker', 'run', '--rm', '--network', 'none', '--read-only',
                '--entrypoint', '/usr/local/bin/python', identity, '-I', '-S', '-c',
                Path(provider_inventory.__file__).read_text(), '/opt/atp/provider'], timeout=60)
            record['images'][role]['provider_sha256'] = raw.decode().strip()
    record['passed'] = True
    return require_image_sources(record, source)


def checked_file(root, record):
    root = Path(root).resolve()
    path = (root / record["path"]).resolve()
    if Path(record["path"]).is_absolute() or not path.is_relative_to(root):
        raise ValueError("manifest input escapes the installation source root")
    if not path.is_file() or sha256(path) != record["sha256"]:
        raise ValueError("manifest input is missing or changed: " + record["path"])
    return path


def load_manifest(path, *, root, require_build_inputs=False):
    value = json.loads(Path(path).read_text())
    errors = sorted(Draft202012Validator(json.loads(SCHEMA.read_text())).iter_errors(value), key=lambda e: str(e.path))
    if errors:
        raise ValueError("invalid runtime manifest: " + errors[0].message)
    if any("native" in flag for flag in value["native"]["rustflags"]):
        raise ValueError("runtime manifest must declare an explicit portable CPU target")
    provider = value["provider"]
    for record in [*value["inputs"], value["native"]["cargo_lock"], provider["phase_patch"],
                   provider["construction_patch"], provider["inventory"]]:
        checked_file(root, record)
    if provider["inventory"]["path"] != provider_inventory.INVENTORY:
        raise ValueError("unexpected effective provider inventory path")
    if require_build_inputs and any(image is None for image in value["images"].values()):
        raise ValueError("base image digests are unresolved; native/application image promotion is blocked")
    return value


def assemble_provider(root, manifest, destination):
    """Apply only to a disposable checkout of the upstream provider pin."""
    provider = manifest['provider']
    actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=destination, text=True).strip()
    if actual != provider['source']['revision']:
        raise ValueError('wrong provider base revision')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=destination):
        raise ValueError('provider assembly requires a clean checkout')
    for patch, expected in [('phase_patch', provider['target_sha256']),
                            ('construction_patch', provider['inventory']['sha256'])]:
        subprocess.run(['git', 'apply', '--whitespace=error', str(checked_file(root, provider[patch]))],
                       cwd=destination, check=True)
        if provider_inventory.digest(destination) != expected:
            raise ValueError('effective provider content mismatch after ' + patch)


def check_provider(root, manifest, repository):
    """Compare the committed package to the intermediate and final build trees."""
    provider = manifest['provider']
    base, target = provider['source']['revision'], provider['target_revision']
    repository = Path(repository).resolve(strict=True)
    if not repository.is_dir():
        raise ValueError('a local provider repository is required')
    with tempfile.TemporaryDirectory(prefix='atp-provider-') as checkout:
        def git(*args):
            subprocess.run(['git', *args], cwd=checkout, check=True)

        git('init', '-q')
        git('fetch', '-q', '--depth=1', '--no-tags', '--no-recurse-submodules',
            str(repository), base, target)
        git('checkout', '-q', '--detach', target)
        if provider_inventory.digest(checkout) != provider['target_sha256']:
            raise ValueError('provider target differs from the reviewed inventory')
        git('checkout', '-q', '--detach', base)
        assemble_provider(root, manifest, checkout)
        return {'base_revision': base, 'target_revision': target,
                'target_sha256': provider['target_sha256'],
                'effective_sha256': provider['inventory']['sha256']}


def prepare_tokenizer(manifest, destination):
    """Publish the exact encoding cache key; existing corrupt bytes fail closed."""
    encoding = manifest["assets"]["context_encoding"]
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    cache = destination / hashlib.sha1(encoding["url"].encode()).hexdigest()
    if cache.exists():
        if sha256(cache) != encoding["sha256"]:
            raise ValueError("installed tokenizer cache differs from the runtime manifest")
        return cache
    with urllib.request.urlopen(encoding["url"], timeout=60) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != encoding["sha256"]:
        raise ValueError("downloaded tokenizer vocabulary differs from the runtime manifest")
    import tempfile
    fd, staging = tempfile.mkstemp(prefix=".encoding-", dir=destination)
    try:
        with os.fdopen(fd, "wb") as stream:
            # This pinned vocabulary is public runtime data, baked by root and
            # consumed by the unprivileged receiver on a read-only filesystem.
            os.fchmod(stream.fileno(), 0o644)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(staging, cache)  # Another initializer cannot be overwritten.
        except FileExistsError:
            if sha256(cache) != encoding["sha256"]:
                raise ValueError("concurrent tokenizer initialization published incompatible bytes") from None
        directory = os.open(destination, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(staging).unlink(missing_ok=True)
    return cache


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--require-build-inputs", action="store_true")
    provider = sub.add_parser('check-provider')
    provider.add_argument('--repository', type=Path, required=True)
    tokenizer = sub.add_parser("prepare-tokenizer")
    tokenizer.add_argument("--destination", type=Path, required=True)
    identity = sub.add_parser('source-identity')
    identity.add_argument('--output', type=Path, required=True)
    images = sub.add_parser('verify-image-sources')
    images.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest(args.manifest, root=args.root,
            require_build_inputs=getattr(args, "require_build_inputs", False))
        if args.command == 'verify-image-sources':
            result = verify_image_sources(args.root)
            args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
            result = {'image_sources_verified': True}
        elif args.command == 'check-provider':
            result = check_provider(args.root, manifest, args.repository)
        elif args.command == "prepare-tokenizer":
            result = {"tokenizer_cache": str(prepare_tokenizer(manifest, args.destination))}
        elif args.command == 'source-identity':
            result = source_identity(args.root)
            args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
            result = {'source_sha256': result['sha256']}
        else:
            result = {"inputs_valid": True, "build_inputs_resolved": all(manifest["images"].values())}
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
