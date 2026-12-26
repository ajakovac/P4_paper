"""Release provenance for NEW executions; never rewrite historical records."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'v10r1'
PROMPT_REVISION = 'v09r3'
PROTOCOL = 'KS_CHECKED_V09'


def provenance():
    names = ['CHECKED_PROTOCOL.md', 'runner/ksu.py', 'runner/e2_group_a.py',
             'runner/e3_composition.py', 'schemas/checked_v09.schema.json',
             'EPISODE_CONTROLS.json', 'PROPOSER_PROFILES.json']
    manifest = ROOT/'V10_SHA256.json'
    return {'runtime_release': VERSION, 'prompt_revision': PROMPT_REVISION,
            'checked_protocol_serialization': PROTOCOL,
            'release_manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None,
            'release_metadata': json.loads((ROOT/'RELEASE_INFO.json').read_text(encoding='utf-8')),
            'scientific_file_sha256': {n: hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}
