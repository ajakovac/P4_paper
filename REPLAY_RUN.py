"""Recheck an archived v09 run directory or ZIP locally; never invoke Codex."""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import sys
import zipfile

from envelope_ui import backend, interactive_shell


def replay(path):
    path=Path(path).expanduser().resolve()
    archive=None
    if path.is_file() and zipfile.is_zipfile(path):
        archive=zipfile.ZipFile(path)
        names=[n for n in archive.namelist() if not n.endswith('/')]
        if len(set(names)) != len(names):
            archive.close()
            raise ValueError('Duplicate archive paths are not supported.')
        read_bytes=archive.read
    elif path.is_dir():
        names=[p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()]
        read_bytes=lambda name:(path/name).read_bytes()
    else:
        raise ValueError('Choose an existing run directory or ZIP archive.')

    def text(name):
        # Match Python read_text's universal-newline handling on Windows/Unix.
        return io.TextIOWrapper(io.BytesIO(read_bytes(name)),encoding='utf-8-sig').read()

    results=[]
    rows={r['run_id']:r for r in backend.rows()}
    try:
        for name in sorted(n for n in names if n.endswith('KSU_RESULT.json')):
            prefix=name[:-len('KSU_RESULT.json')]
            rid=prefix.rstrip('/').rsplit('/',1)[-1] if prefix else (path.name if path.is_dir() else path.stem)
            if rid not in rows:
                raise ValueError('Unknown archived run ID: '+rid)
            required=['CURRENT_TASK.dspl','VISIBLE_KS.dspl','TRANSITION_OUTPUT.json','KS_AFTER.dspl']
            if any(prefix+x not in names for x in required):
                raise ValueError('Incomplete response/state archive: '+prefix)
            row=rows[rid]
            if text(prefix+'CURRENT_TASK.dspl') != backend.read(backend.ROOT/row['task_file']):
                raise ValueError('Archived task differs from the release task: '+rid)
            ks=text(prefix+'VISIBLE_KS.dspl')
            response=json.loads(text(prefix+'TRANSITION_OUTPUT.json'))
            saved=json.loads(text(name))
            if saved.get('episode_controls') != backend.policy(row):
                raise ValueError('Archived episode controls differ from this release: '+rid)
            actual=backend.gate(row,ks,response)
            comparisons={
                'decision':actual['decision']==saved['decision'],
                'reason':actual['reason']==saved['reason'],
                'admitted':actual['admitted']==saved.get('admitted',[]),
                'ks_before_hash':backend.ksu.digest(ks)==saved['ks_before_sha256'],
                'ks_after_hash':backend.ksu.digest(actual['ks_after'])==saved['ks_after_sha256'],
                'ks_after_text':actual['ks_after']==text(prefix+'KS_AFTER.dspl'),
            }
            results.append({'run_id':rid,'recorded_decision':saved['decision'],
                            'replayed_decision':actual['decision'],
                            'matches':all(comparisons.values()),'checks':comparisons})
    finally:
        if archive is not None:archive.close()
    if not results:
        raise ValueError('No archived episode records were found.')
    return results


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive',nargs='?',help='run directory or ZIP; the source is never edited')
    args=ap.parse_args(argv)
    selected=args.archive or input('Archived run directory or ZIP: ').strip().strip('"')
    try:
        results=replay(selected)
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
        print('Replay could not be completed:',exc)
        return 2
    for r in results:
        print(r['run_id'],r['recorded_decision'],'->',r['replayed_decision'],
              'MATCH' if r['matches'] else 'MISMATCH')
    print('Offline archive replay only; no provider call or model-response repair.')
    return 0 if all(r['matches'] for r in results) else 4


if __name__=='__main__':
    EXIT_CODE=main([] if interactive_shell() else None)
    if not interactive_shell():raise SystemExit(EXIT_CODE)
