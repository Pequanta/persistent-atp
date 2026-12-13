"""Measure the installed provider without importing it. Also runs in bare images."""
import hashlib
import json
from pathlib import Path
import sys


INVENTORY = 'patches/mathematics-ai-atp/phase4-inventory.json'


def inventory(root):
    root = Path(root)
    files = {}
    package = root / 'maths_ai'
    if package.is_symlink() or not package.is_dir():
        raise ValueError('missing provider package')
    for path in [root / 'pyproject.toml', root / 'uv.lock', *package.rglob('*')]:
        relative = path.relative_to(root)
        if '__pycache__' in relative.parts or '.pytest_cache' in relative.parts:
            continue
        if path.is_symlink():
            # The upstream source includes data links. Never read their targets.
            if path.parent == root:
                raise ValueError('provider build input is a symlink')
            data = b'link\0' + str(path.readlink()).encode()
        elif path.is_dir():
            continue
        else:
            data = path.read_bytes()
        files[str(relative)] = hashlib.sha256(data).hexdigest()
    return (json.dumps(files, sort_keys=True, indent=2) + '\n').encode()


def digest(root):
    return hashlib.sha256(inventory(root)).hexdigest()


if __name__ == '__main__':
    print(digest(sys.argv[1]))
