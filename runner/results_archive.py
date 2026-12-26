"""Build result tables from saved records. No model calls or response repairs."""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import shutil
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / 'results' / 'paper35'
RAW_REQUIRED = ('KSU_RESULT.json', 'CURRENT_TASK.dspl', 'VISIBLE_KS.dspl',
                'TRANSITION_OUTPUT.json', 'KS_AFTER.dspl', 'REQUEST.txt',
                'PROPOSER_CONFIGURATION.json', 'codex_version.txt')
DECISIONS = {'ACCEPT', 'REJECT', 'NO_LOCAL_SOLUTION', 'EXECUTION_ERROR', 'NOT_ATTEMPTED', 'INCOMPLETE'}
TITLES = {'ACCEPT': 'Accept', 'REJECT': 'Reject',
          'NO_LOCAL_SOLUTION': 'No local sol.', 'EXECUTION_ERROR': 'Execution error',
          'NOT_ATTEMPTED': 'Not attempted', 'INCOMPLETE': 'Incomplete record'}


class ArchiveError(ValueError):
    pass


def read(path):
    return Path(path).read_text(encoding='utf-8-sig')


def json_read(path):
    return json.loads(read(path))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(root, name):
    """All manifest paths must resolve inside this archive."""
    root = Path(root).resolve()
    result = (root / name).resolve()
    if not result.is_relative_to(root):
        raise ArchiveError('Path leaves archive: ' + str(name))
    return result


def verify_sources(root=PAPER):
    root = Path(root)
    hashes = json_read(root / 'SOURCE_SHA256.json')
    for name, expected in hashes.items():
        path = local(root, name)
        if not path.is_file() or digest(path) != expected:
            raise ArchiveError('Missing or changed preserved source: ' + name)
    return len(hashes)


def reader_records(path):
    """Read only explicit RESULT blocks; do not infer answers from task examples."""
    records = {}
    for block in re.split(r'^RESULT ', read(path), flags=re.M)[1:]:
        episode = block.splitlines()[0].strip()
        def field(label):
            found = re.search(r'^  ' + re.escape(label) + r': (.+)$', block, re.M)
            return found.group(1).strip() if found else None
        if episode in records:
            raise ArchiveError('Duplicate reader-summary episode: ' + episode)
        answer = field('Proposer answer')
        outcome = field('Proposer outcome')
        if answer:
            if ' = ' not in answer:
                raise ArchiveError('Malformed proposer answer: ' + episode)
            unknown, value = answer.split(' = ', 1)
            outcome = 'SOLUTION'
        else:
            unknown = value = None
        if outcome not in ('SOLUTION', 'NO_LOCAL_SOLUTION'):
            raise ArchiveError('Missing proposer outcome: ' + episode)
        records[episode] = {'outcome': outcome, 'binding_unknown': unknown,
                            'binding_value': value, 'route': field('Proposed route'),
                            'decision': field('KSU'), 'reason': field('Reason')}
    return records


def check_same(saved, actual, keys, label):
    for key in keys:
        if saved.get(key) != actual.get(key):
            raise ArchiveError(label + ': conflicting ' + key)


def raw_metadata(folder):
    cfg = json_read(folder / 'PROPOSER_CONFIGURATION.json')
    pre = json_read(folder / 'PRE_ENVELOPE.json') if (folder / 'PRE_ENVELOPE.json').is_file() else {}
    request = read(folder / 'REQUEST.txt')
    # The v10r1 runtime retains the exact v09r3 scientific prompt.
    prompt_revision = 'v09r3' if request.startswith(read(ROOT / 'CHECKED_PROTOCOL.md')) else None
    return {'model': cfg.get('model'), 'reasoning_effort': cfg.get('reasoning_effort'),
            'profile': cfg.get('profile'), 'client_version': read(folder / 'codex_version.txt').strip(),
            'recorded_envelope_version': pre.get('envelope_version'),
            'runtime_release': pre.get('runtime_release'),
            'request_sha256': pre.get('request_sha256'),
            'prompt_revision': prompt_revision,
            'prompt_evidence': 'saved REQUEST.txt' if prompt_revision else 'not identified',
            'provider_snapshot': None, 'temperature': None, 'top_p': None, 'seed': None}


def paper_rows(root=PAPER, verify=True):
    root = Path(root)
    if verify:
        verify_sources(root)
    manifest = json_read(root / 'ARCHIVE_MANIFEST.json')
    result = []
    seen = set()
    for spec in manifest['passes']:
        summary = json_read(local(root, spec['summary']))
        ids = [r['run_id'] for r in summary]
        expected = [r['run_id'] for r in spec['episodes']]
        if ids != expected or len(set(ids)) != len(ids):
            raise ArchiveError('Incomplete, reordered or duplicate pass: ' + spec['pass_id'])
        reader = reader_records(local(root, spec['reader_summary']))
        if set(reader) != {r['episode_id'] for r in spec['episodes']}:
            raise ArchiveError('Reader-summary coverage differs: ' + spec['pass_id'])
        previous_after = None
        for index, (saved, episode) in enumerate(zip(summary, spec['episodes'])):
            key = (spec['pass_id'], saved['run_id'])
            if key in seen:
                raise ArchiveError('Duplicate episode: ' + repr(key))
            seen.add(key)
            observed = reader[episode['episode_id']]
            check_same(saved, observed, ('decision', 'reason'), repr(key))
            if saved['decision'] not in {'ACCEPT', 'REJECT', 'NO_LOCAL_SOLUTION'}:
                raise ArchiveError('Unexpected historical outcome: ' + repr(key))
            if saved['decision'] == 'NO_LOCAL_SOLUTION' and observed['outcome'] != 'NO_LOCAL_SOLUTION':
                raise ArchiveError('No-solution category disagrees with proposer: ' + repr(key))
            if saved['decision'] != 'ACCEPT':
                if saved.get('admitted') or saved['ks_before_sha256'] != saved['ks_after_sha256']:
                    raise ArchiveError('Non-accepted response changed KS: ' + repr(key))
            if spec['experiment'] in ('E1', 'E3') and previous_after is not None:
                if previous_after != saved['ks_before_sha256']:
                    raise ArchiveError('Broken persistent-state chain: ' + repr(key))
            previous_after = saved['ks_after_sha256']
            raw_rel = spec['raw_records'].get(saved['run_id'])
            metadata = {'model': None, 'reasoning_effort': None, 'client_version': None,
                        'prompt_revision': spec.get('declared_prompt_revision'),
                        'prompt_evidence': spec.get('declared_prompt_evidence') or 'not recorded'}
            if raw_rel:
                folder = local(root, raw_rel)
                if any(not (folder / n).is_file() for n in RAW_REQUIRED):
                    raise ArchiveError('Incomplete declared raw archive: ' + raw_rel)
                raw_saved = json_read(folder / 'KSU_RESULT.json')
                check_same(saved, raw_saved, ('decision', 'reason', 'admitted',
                           'ks_before_sha256', 'ks_after_sha256', 'episode_controls'), raw_rel)
                response = json_read(folder / 'TRANSITION_OUTPUT.json')
                raw_outcome = {'outcome': response['outcome'],
                               'binding_unknown': response['binding'].get('unknown') or None,
                               'binding_value': response['binding'].get('value') or None,
                               'route': response.get('route') or None}
                check_same(observed, raw_outcome, ('outcome', 'binding_unknown', 'binding_value', 'route'), raw_rel)
                metadata = raw_metadata(folder)
            number = len(result) + 1
            result.append({'case_id': f'P{number:02d}', 'number': number,
                           'pass_id': spec['pass_id'], 'pass_label': spec['label'],
                           'experiment': spec['experiment'], 'run_id': saved['run_id'],
                           'episode_id': episode['episode_id'], **observed,
                           'admitted': saved.get('admitted', []),
                           'new_reusable_elements': len(saved.get('admitted', [])),
                           'episode_controls': saved['episode_controls'],
                           'ks_before_sha256': saved['ks_before_sha256'],
                           'ks_after_sha256': saved['ks_after_sha256'],
                           'e2_task_code': saved.get('e2_static', {}).get('primary_code'),
                           'evidence_level': 'raw' if raw_rel else 'summary',
                           'summary_file': spec['summary'], 'summary_record_index': index,
                           'reader_summary_file': spec['reader_summary'],
                           'raw_directory': raw_rel, 'metadata': metadata})
    if len(result) != manifest['expected_episode_count']:
        raise ArchiveError('Historical episode count differs from archive manifest.')
    return manifest, result


def totals(rows):
    counts = Counter(r['decision'] for r in rows)
    return {'episodes': len(rows), 'accepted': counts['ACCEPT'], 'rejected': counts['REJECT'],
            'confirmed_no_local_solution': counts['NO_LOCAL_SOLUTION'],
            'execution_errors': counts['EXECUTION_ERROR'], 'not_attempted': counts['NOT_ATTEMPTED'],
            'incomplete_records': counts['INCOMPLETE'],
            'raw_records': sum(r['evidence_level'] == 'raw' for r in rows),
            'summary_only_records': sum(r['evidence_level'] == 'summary' for r in rows)}


def tex(text):
    replacements = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$',
                    '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}',
                    '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(replacements.get(c, c) for c in str(text))


def output_value(row):
    if row['outcome'] == 'NO_LOCAL_SOLUTION':
        return 'No local solution'
    return row.get('binding_value') or '--'


def table_tex(rows, table_url, historical=True):
    caption = ('Recorded outcomes of the 35 reported episode executions. These are not 35 independent problems: '
               'task instances recur with different Knowledge Space states or episode permissions, and state '
               'propagates within E1 and E3. R denotes a complete raw record; S denotes summary-level evidence. '
               'NLS in the proposal column denotes a no-local-solution response. '
               "``No local sol.'' means that the recorded external check confirmed no admissible local route "
               'under the episode controls. It does not denote a missing response. '
               r'The same table and its source files are available in the \href{' + table_url + r'}{results archive}.')
    if not historical:
        caption = ('New execution records, separate from the historical paper results. '
               'Unattempted episodes, incomplete records and execution errors are separate categories. '
                   'R denotes a raw response/state record and S a summary record. '
                   'Episode executions are not independent problems.')
    lines = [r'% Generated by runner/results_archive.py. Edit source records, not this table.',
             r'\begingroup', r'\small', r'\setlength{\tabcolsep}{3pt}',
             r'\setlength{\LTcapwidth}{\linewidth}',
             r'\begin{longtable}{@{}rp{.07\linewidth}p{.17\linewidth}p{.17\linewidth}p{.23\linewidth}rp{.07\linewidth}@{}}',
             r'\caption{' + caption + r'}\label{tab:paper35-records}\\',
             r'\hline', r'No. & Pass & Episode & Proposed output & External decision & New KS & Files\\',
             r'\hline', r'\endfirsthead',
             r'\multicolumn{7}{l}{\tablename\ \thetable\ (continued)}\\', r'\hline',
             r'No. & Pass & Episode & Proposed output & External decision & New KS & Files\\',
             r'\hline', r'\endhead', r'\hline', r'\endfoot']
    for row in rows:
        value = 'NLS' if row['outcome'] == 'NO_LOCAL_SOLUTION' else output_value(row)
        record = ('R' if row['evidence_level'] == 'raw' else
                  'I' if row['decision'] == 'INCOMPLETE' else
                  '--' if row['decision'] == 'NOT_ATTEMPTED' else 'S')
        source = row.get('raw_directory') or row.get('summary_file')
        if historical and source:
            source_url = table_url.rsplit('/', 1)[0] + '/' + quote(source, safe='/')
            if row.get('raw_directory'):
                source_url = source_url.replace('/blob/', '/tree/', 1)
            record = r'\href{' + source_url + '}{' + record + '}'
        lines.append(' & '.join([str(row['number']), tex(row['pass_label']),
                     r'\texttt{' + tex(row['episode_id']) + '}',
                     r'\texttt{' + tex(value) + '}', tex(TITLES[row['decision']]),
                     str(row['new_reusable_elements']), record]) + r'\\')
    counts = totals(rows)
    lines += [r'\hline', r'\multicolumn{7}{@{}p{.96\linewidth}@{}}{Totals: ' +
              f"{counts['accepted']} accepted solutions; {counts['rejected']} rejected responses; " +
              f"{counts['confirmed_no_local_solution']} confirmed no-local-solution responses. " +
              (f"{counts['execution_errors']} execution errors; {counts['not_attempted']} unattempted; {counts['incomplete_records']} incomplete. " if not historical else '') +
              r'The New KS column counts reusable additions, excluding stored task facts.}\\',
              r'\end{longtable}', r'\endgroup', '']
    return '\n'.join(lines)


def file_url(manifest, relative, directory=False):
    base = manifest['repository_base'].rstrip('/')
    ref = quote(manifest['repository_ref'], safe='')
    return base + ('/tree/' if directory else '/blob/') + ref + '/results/paper35/' + quote(relative, safe='/')


def render(rows, manifest, historical=True):
    counts = totals(rows)
    table_url = file_url(manifest, 'PAPER35_RESULTS.md') if historical else ''
    title = 'P4: the 35 reported episode executions' if historical else 'P4: new execution records'
    md = ['# ' + title, '',
          'Generated from saved records by `BUILD_PAPER_RESULTS.py`. No model was called.' if historical else
          'Generated from this new execution. These records do not replace the historical paper results.', '',
          'Episode executions are not 35 independent problems. Task instances recur with different KS states '
          'or permissions; E1 and E3 propagate state within each pass.', '',
          'R = complete raw record; S = summary-level evidence. "No local sol." is a confirmed '
          'no-local-solution response under the episode controls, not a missing response.', '',
          '| No. | Pass | Episode | Proposer output | External decision | New KS | Evidence |',
          '| ---: | --- | --- | --- | --- | ---: | --- |']
    for row in rows:
        source = row.get('raw_directory') or row.get('summary_file')
        evidence = ('R' if row['evidence_level'] == 'raw' else 'I' if row['decision'] == 'INCOMPLETE'
                    else '--' if row['decision'] == 'NOT_ATTEMPTED' else 'S')
        link = f'[{evidence}]({quote(source, safe="/")})' if source else evidence
        md.append('| ' + ' | '.join([str(row['number']), row['pass_label'], '`'+row['episode_id']+'`',
                  output_value(row), TITLES[row['decision']], str(row['new_reusable_elements']), link]) + ' |')
    md += ['', '## Counts', '', '| Pass | Episodes | Accept | Reject | Confirmed no local solution |' +
           ('' if historical else ' Execution errors | Not attempted | Incomplete |'),
           '| --- | ---: | ---: | ---: | ---: |' + ('' if historical else ' ---: | ---: | ---: |')]
    for label in dict.fromkeys(r['pass_label'] for r in rows):
        group = [r for r in rows if r['pass_label'] == label]
        c = totals(group)
        md.append(f"| {label} | {c['episodes']} | {c['accepted']} | {c['rejected']} | {c['confirmed_no_local_solution']} |" +
                  ('' if historical else f" {c['execution_errors']} | {c['not_attempted']} | {c['incomplete_records']} |"))
    md.append(f"| **Total** | **{counts['episodes']}** | **{counts['accepted']}** | **{counts['rejected']}** | **{counts['confirmed_no_local_solution']}** |" +
              ('' if historical else f" **{counts['execution_errors']}** | **{counts['not_attempted']}** | **{counts['incomplete_records']}** |"))
    md += ['', '## Diagnostics and provenance', '',
           'Rejection is a decision on the submitted response; it does not necessarily mean that its proposed '
           'binding was wrong. Missing metadata remain null in the JSON/CSV files.', '']
    for row in rows:
        meta = row['metadata']
        md += [f"- **{row['case_id']} {row['pass_label']} / {row['episode_id']}**: {row.get('reason') or 'No result.'} "
               f"Route: `{row.get('route') or '--'}`. "
               f"Model: `{meta.get('model') or 'not recorded'}`; reasoning: `{meta.get('reasoning_effort') or 'not recorded'}`; "
               f"client: `{meta.get('client_version') or 'not recorded'}`; prompt: `{meta.get('prompt_revision') or 'not recorded'}`. "
               f"Prompt evidence: {meta.get('prompt_evidence') or 'not recorded'}."]
    columns = ['case_id','pass_id','episode_id','run_id','outcome','binding_value','route','decision','reason',
               'new_reusable_elements','evidence_level','summary_file','summary_record_index','reader_summary_file',
               'raw_directory','ks_before_sha256','ks_after_sha256','e2_task_code','model','reasoning_effort',
               'client_version','prompt_revision','prompt_evidence']
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        flat = {key: row.get(key) for key in columns}
        flat.update({key: row['metadata'].get(key) for key in
                     ('model','reasoning_effort','client_version','prompt_revision','prompt_evidence')})
        writer.writerow(flat)
    table = table_tex(rows, table_url, historical)
    appendix = (r'\section{Consolidated Experimental Records}' + '\n' +
                r'\label{app:paper35-records}' + '\n\n' +
                'Table~\\ref{tab:paper35-records} collects the two E1 passes and the E2 and E3 episodes. '
                'The archive preserves outcome summaries for all 35 executions and complete raw records for 13. '
                'The other 22 entries are supported by saved summaries; their original complete raw records '
                'are not included. Missing invocation metadata are left unspecified.\n\n' + table)
    payload = {'cohort': manifest.get('cohort'), 'archive_release': manifest.get('curation_release'),
               'independent_problems': False, 'totals': counts, 'rows': rows}
    return {'RESULTS.md': '\n'.join(md) + '\n', 'RESULTS.csv': stream.getvalue(),
            'RESULTS.json': json.dumps(payload, indent=2, ensure_ascii=True) + '\n',
            'RESULTS.tex': table, 'APPENDIX.tex': appendix}


def build_paper(root=PAPER, check=False, pdf=False):
    root = Path(root)
    manifest, rows = paper_rows(root)
    outputs = render(rows, manifest)
    names = {'RESULTS.md': 'PAPER35_RESULTS.md', 'RESULTS.csv': 'PAPER35_RESULTS.csv',
             'RESULTS.json': 'PAPER35_RESULTS.json', 'RESULTS.tex': 'PAPER35_RESULTS.tex',
             'APPENDIX.tex': 'PAPER35_APPENDIX.tex'}
    for name, content in outputs.items():
        target = root / names[name]
        if check:
            if not target.is_file() or read(target) != content:
                raise ArchiveError('Generated table is missing or stale: ' + target.name)
        else:
            target.write_bytes(content.encode('utf-8'))
    if pdf:
        if check:
            raise ArchiveError('--check and --pdf are separate operations.')
        compile_pdf(root)
    return totals(rows)


def compile_pdf(root=PAPER):
    root = Path(root)
    engine = shutil.which('pdflatex')
    if not engine:
        raise ArchiveError('PDF generation requires pdflatex. The JSON, CSV, Markdown and LaTeX need only Python.')
    import os
    import tempfile
    wrapper = (r'\documentclass[10pt,a4paper]{article}' + '\n' +
               r'\usepackage[margin=18mm]{geometry}' + '\n' +
               r'\usepackage[T1]{fontenc}\usepackage{lmodern,longtable}' + '\n' +
               r'\usepackage[colorlinks=true,urlcolor=blue,linkcolor=blue]{hyperref}' + '\n' +
               r'\begin{document}\appendix\setcounter{section}{2}\input{PAPER35_APPENDIX.tex}\end{document}' + '\n')
    with tempfile.TemporaryDirectory(prefix='p4_table_') as td:
        work = Path(td)
        (work/'table.tex').write_text(wrapper, encoding='utf-8')
        (work/'PAPER35_APPENDIX.tex').write_bytes((root/'PAPER35_APPENDIX.tex').read_bytes())
        env = dict(os.environ, SOURCE_DATE_EPOCH='1798156800', FORCE_SOURCE_DATE='1')
        for _ in range(2):
            proc = subprocess.run([engine,'-interaction=nonstopmode','-halt-on-error','table.tex'],
                                  cwd=work, env=env, capture_output=True, text=True, timeout=90)
            if proc.returncode:
                raise ArchiveError('LaTeX table build failed:\n' + proc.stdout[-2000:])
        log = read(work/'table.log')
        if 'Overfull \\hbox' in log or 'undefined' in log.lower():
            raise ArchiveError('LaTeX table has an overflow or undefined reference; inspect its layout.')
        (root/'PAPER35_RESULTS.pdf').write_bytes((work/'table.pdf').read_bytes())
    return root/'PAPER35_RESULTS.pdf'


def new_execution_rows(parent, planned, label):
    """Include unattempted episodes; never substitute an expected answer."""
    parent = Path(parent)
    summary = json_read(parent/'SUMMARY.json') if (parent/'SUMMARY.json').is_file() else []
    if [r['run_id'] for r in summary] != [r['run_id'] for r in planned][:len(summary)]:
        raise ArchiveError('New run has duplicate, unknown or reordered episode IDs: ' + str(parent))
    saved_by_id = {r['run_id']: r for r in summary}
    result = []
    for i, episode in enumerate(planned):
        rid = episode['run_id']
        saved = saved_by_id.get(rid, {})
        folder = parent/rid
        response_path = folder/'TRANSITION_OUTPUT.json'
        response = json_read(response_path) if response_path.is_file() else {}
        started = (folder/'REQUEST.txt').is_file() or (folder/'PRE_ENVELOPE.json').is_file()
        decision = saved.get('decision', 'INCOMPLETE' if started else 'NOT_ATTEMPTED')
        if decision not in DECISIONS:
            raise ArchiveError('Unknown decision in new execution: ' + str(decision))
        raw = all((folder/n).is_file() for n in RAW_REQUIRED)
        metadata = raw_metadata(folder) if raw else {}
        result.append({'case_id': f'N{i+1:02d}', 'number': i+1, 'pass_id': label,
                       'pass_label': label, 'experiment': label.split('/')[0], 'run_id': rid,
                       'episode_id': episode['episode_id'], 'outcome': response.get('outcome'),
                       'binding_value': response.get('binding',{}).get('value') or None,
                       'route': response.get('route') or None, 'decision': decision,
                       'reason': saved.get('reason') or ('Request started; no completed KSU result was saved.' if started and not saved else None),
                       'new_reusable_elements': len(saved.get('admitted',[])),
                       'admitted': saved.get('admitted',[]), 'metadata': metadata,
                       'evidence_level': 'raw' if raw else 'partial' if decision=='INCOMPLETE' else 'unattempted' if not saved else 'summary',
                       'summary_file': 'SUMMARY.json' if saved else None,
                       'raw_directory': rid if raw or started else None})
    return result


def export_new_run(parent, planned, label):
    rows = new_execution_rows(parent, planned, label)
    files = render(rows, {'cohort':'new_execution','curation_release':'v10r1'}, historical=False)
    for name, content in files.items():
        if name == 'APPENDIX.tex':
            continue
        (Path(parent)/('EPISODE_'+name)).write_bytes(content.encode('utf-8'))
    return totals(rows)


def export_new_batch(parent, passes):
    result = []
    for spec in passes:
        folder = Path(parent)/spec['directory']
        for row in new_execution_rows(folder, spec['episodes'], spec['label']):
            row['number'] = len(result)+1
            row['case_id'] = f'N{row["number"]:02d}'
            for key in ('summary_file', 'raw_directory'):
                if row.get(key):
                    row[key] = spec['directory']+'/'+row[key]
            result.append(row)
    files = render(result, {'cohort':'new_execution','curation_release':'v10r1'}, historical=False)
    for name, content in files.items():
        if name != 'APPENDIX.tex':
            (Path(parent)/('EPISODE_'+name)).write_bytes(content.encode('utf-8'))
    return totals(result)
