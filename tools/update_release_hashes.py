"""Refresh the runtime distribution manifest after an intentional release edit."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {'.git', '__pycache__', '.venv', '.codex', 'node_modules', 'runs'}


def main():
    result = {}
    for path in sorted(ROOT.rglob('*')):
        relative = path.relative_to(ROOT)
        if not path.is_file() or any(p in SKIP for p in relative.parts):
            continue
        if path.name == 'V10_SHA256.json' or path.suffix in ('.pyc', '.pyo'):
            continue
        if path.name == 'auth.json' or path.name == '.env' or path.name.startswith('.env.'):
            continue
        result[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT/'V10_SHA256.json').write_bytes((json.dumps(result, indent=2)+'\n').encode('utf-8'))
    print('Release files hashed:', len(result))
    print('The independent scientific/source hash manifests were not changed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
