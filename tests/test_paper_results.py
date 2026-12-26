"""Regression checks for published evidence and separation of NEW executions."""
import contextlib
import csv
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import envelope_ui as ui
from runner import results_archive as archive
from REPLAY_RUN import replay


class PaperEvidenceTests(unittest.TestCase):
    def test_all_35_historical_observations_and_three_distinct_rejections(self):
        with patch.object(ui.backend.transport, 'execute_request') as invoke:
            manifest, rows = archive.paper_rows()
            counts = archive.totals(rows)
            self.assertEqual((counts['episodes'], counts['accepted'], counts['rejected'],
                              counts['confirmed_no_local_solution']), (35, 25, 3, 7))
            self.assertEqual(counts['raw_records'], 13)
            self.assertEqual(counts['summary_only_records'], 22)
            rejected = [(r['pass_id'],r['episode_id']) for r in rows if r['decision']=='REJECT']
            self.assertEqual(rejected, [('E1_pass2','T6_post'),('E2','E2T3'),('E3','E3T4')])
            self.assertEqual(rows[10]['decision'], 'ACCEPT')
            self.assertEqual(rows[21]['outcome'], 'NO_LOCAL_SOLUTION')
            invoke.assert_not_called()

    def test_missing_metadata_are_not_filled_from_current_profile(self):
        _, rows = archive.paper_rows()
        for row in rows:
            if row['evidence_level']=='summary':
                self.assertIsNone(row['metadata']['model'])
                self.assertIsNone(row['metadata']['client_version'])
            else:
                self.assertEqual(row['metadata']['model'], 'gpt-5.6-terra')
                self.assertEqual(row['metadata']['reasoning_effort'], 'medium')
                self.assertEqual(row['metadata']['prompt_revision'], 'v09r3')

    def test_generated_csv_json_and_latex_cover_the_same_rows(self):
        archive.build_paper(check=True)
        payload = archive.json_read(archive.PAPER/'PAPER35_RESULTS.json')
        with (archive.PAPER/'PAPER35_RESULTS.csv').open(newline='',encoding='utf-8') as f:
            csv_rows = list(csv.DictReader(f))
        self.assertEqual([r['case_id'] for r in csv_rows], [r['case_id'] for r in payload['rows']])
        self.assertEqual([r['decision'] for r in csv_rows], [r['decision'] for r in payload['rows']])
        text = archive.read(archive.PAPER/'PAPER35_RESULTS.tex')
        for r in payload['rows']:
            self.assertIn(str(r['number'])+' & '+r['pass_label']+' & ', text)
        self.assertIn('not 35 independent problems',text)
        self.assertIn('PAPER35_RESULTS.md',text)

    def test_all_13_raw_records_replay_without_provider(self):
        with patch.object(ui.backend.transport,'execute_request') as invoke:
            records = replay(archive.PAPER/'sources')
            self.assertEqual(len(records),13)
            self.assertTrue(all(r['matches'] for r in records))
            self.assertEqual(sum(r['recorded_decision']=='REJECT' for r in records),2)
            invoke.assert_not_called()

    def test_scientific_files_are_byte_identical(self):
        hashes = archive.json_read(ROOT/'SCIENTIFIC_SHA256.json')
        self.assertEqual(len(hashes),65)
        for name, sha in hashes.items():
            self.assertEqual(archive.digest(ROOT/name),sha,name)

    def copy_archive(self, folder):
        target = Path(folder)/'archive'
        shutil.copytree(archive.PAPER,target)
        return target

    def test_changed_source_is_detected_before_regeneration(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.copy_archive(td)
            file = root/'sources/E2/SUMMARY.json'
            file.write_bytes(file.read_bytes()+b' ')
            with self.assertRaisesRegex(archive.ArchiveError,'changed preserved source'):
                archive.build_paper(root)

    def test_summary_disagreement_is_rejected_even_without_hash_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.copy_archive(td)
            file = root/'sources/E2/SUMMARY.json'
            value = archive.json_read(file);value[0]['decision']='REJECT'
            file.write_text(json.dumps(value),encoding='utf-8')
            with self.assertRaisesRegex(archive.ArchiveError,'conflicting decision'):
                archive.paper_rows(root,verify=False)

    def test_declared_raw_record_cannot_silently_disappear(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.copy_archive(td)
            (root/'sources/E3/E3T4/TRANSITION_OUTPUT.json').unlink()
            with self.assertRaisesRegex(archive.ArchiveError,'Incomplete declared raw archive'):
                archive.paper_rows(root,verify=False)

    def test_outdated_generated_table_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.copy_archive(td)
            (root/'PAPER35_RESULTS.csv').write_text('stale',encoding='utf-8')
            with self.assertRaisesRegex(archive.ArchiveError,'stale'):
                archive.build_paper(root,check=True)

    def test_manifest_paths_cannot_escape_evidence_folder(self):
        with self.assertRaisesRegex(archive.ArchiveError,'leaves archive'):
            archive.local(archive.PAPER,'../../outside')

    def test_table_menu_is_offline_and_needs_no_model_selection(self):
        with patch.object(ui.backend.transport,'execute_request') as invoke, \
             patch.object(ui.backend.transport,'select_proposer_configuration_interactive') as choose, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.run_action('paper-results'),0)
            invoke.assert_not_called();choose.assert_not_called()


class NewExecutionTests(unittest.TestCase):
    def test_complete_new_batch_has_35_rows_and_separate_initial_states(self):
        from test_checked import response, padded
        starts=[]
        def synthetic_trial(row,ks,parent):
            if row['run_id'] in ('01','E2T1','E3T1'):
                starts.append((row['run_id'],ks))
            task=ui.backend.read(ROOT/row['task_file'])
            data=padded(response(ks,task,row['task_id'],row['run_id']))
            result=ui.backend.gate(row,ks,data)
            after=result.pop('ks_after')
            folder=parent/row['run_id'];folder.mkdir()
            (folder/'TRANSITION_OUTPUT.json').write_text(json.dumps(data),encoding='utf-8')
            return after,result
        with tempfile.TemporaryDirectory() as td, \
             patch.object(ui.backend,'trial',side_effect=synthetic_trial) as trial, \
             patch.object(ui.backend.transport,'execute_request') as provider, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.backend.paper35(Path(td)),0)
            self.assertEqual(trial.call_count,35)
            provider.assert_not_called()
            batch=next(Path(td).iterdir())
            payload=archive.json_read(batch/'EPISODE_RESULTS.json')
            self.assertEqual(len(payload['rows']),35)
            self.assertEqual(len({r['case_id'] for r in payload['rows']}),35)
            self.assertEqual(payload['totals']['not_attempted'],0)
            self.assertEqual(payload['totals']['execution_errors'],0)
            self.assertEqual(starts[0],starts[1])
            self.assertEqual([x[0] for x in starts],['01','01','E2T1','E3T1'])

    def fake_pass(self, group, run_id=None, output_root=None, run_folder=None):
        parent = Path(run_folder);parent.mkdir(parents=True)
        planned = [r for r in ui.backend.rows() if ui.backend.group(r)==group]
        record = {'run_id':planned[0]['run_id'],'decision':'REJECT',
                  'reason':'synthetic offline test','admitted':[]}
        (parent/'SUMMARY.json').write_text(json.dumps([record]),encoding='utf-8')
        return 4

    def test_new_batch_continues_after_scientific_rejection_and_marks_unattempted(self):
        original = archive.digest(archive.PAPER/'PAPER35_RESULTS.json')
        with tempfile.TemporaryDirectory() as td, \
             patch.object(ui.backend,'experiment',side_effect=self.fake_pass) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.backend.paper35(Path(td)),4)
            self.assertEqual([c.args[0] for c in run.call_args_list],['E1','E1','E2','E3'])
            batch = next(Path(td).iterdir())
            payload = archive.json_read(batch/'EPISODE_RESULTS.json')
            self.assertEqual(payload['cohort'],'new_execution')
            self.assertEqual(payload['totals']['episodes'],35)
            self.assertEqual(payload['totals']['rejected'],4)
            self.assertEqual(payload['totals']['not_attempted'],31)
            self.assertEqual(payload['totals']['confirmed_no_local_solution'],0)
            self.assertEqual(archive.digest(archive.PAPER/'PAPER35_RESULTS.json'),original)

    def test_transport_failure_stops_batch_and_preserves_execution_error_category(self):
        def fail(group,run_folder):
            parent=Path(run_folder);parent.mkdir(parents=True)
            (parent/'SUMMARY.json').write_text(json.dumps([{'run_id':'01','decision':'EXECUTION_ERROR',
                'reason':'synthetic missing client','admitted':[]}]),encoding='utf-8')
            return 5
        with tempfile.TemporaryDirectory() as td,patch.object(ui.backend,'experiment',side_effect=fail) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.backend.paper35(Path(td)),5)
            self.assertEqual(run.call_count,1)
            batch=next(Path(td).iterdir())
            c=archive.json_read(batch/'EPISODE_RESULTS.json')['totals']
            self.assertEqual(c['execution_errors'],1)
            self.assertEqual(c['not_attempted'],34)
            self.assertEqual(c['confirmed_no_local_solution'],0)

    def test_interruption_leaves_batch_table_with_interruption_status(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(ui.backend,'experiment',side_effect=KeyboardInterrupt), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(KeyboardInterrupt):ui.backend.paper35(Path(td))
            batch=next(Path(td).iterdir())
            status=archive.json_read(batch/'BATCH_STATUS.json')
            self.assertEqual(status['exit_code'],130)
            self.assertEqual(status['counts']['not_attempted'],35)

    def test_duplicate_new_episode_records_are_rejected(self):
        planned=ui.backend.rows()[:2]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/'SUMMARY.json').write_text(json.dumps([{'run_id':'01'},{'run_id':'01'}]),encoding='utf-8')
            with self.assertRaisesRegex(archive.ArchiveError,'duplicate, unknown or reordered'):
                archive.new_execution_rows(p,planned,'E1')

    def test_interrupted_started_call_is_not_reported_as_unattempted_or_no_solution(self):
        planned=ui.backend.rows()[:2]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'01').mkdir()
            (root/'01/REQUEST.txt').write_text('synthetic started request',encoding='utf-8')
            rows=archive.new_execution_rows(root,planned,'E1')
            self.assertEqual(rows[0]['decision'],'INCOMPLETE')
            self.assertEqual(rows[1]['decision'],'NOT_ATTEMPTED')
            self.assertEqual(archive.totals(rows)['confirmed_no_local_solution'],0)


if __name__ == '__main__':
    unittest.main()
