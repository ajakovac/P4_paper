"""Offline regression tests for startup, audit records and IDE exit handling."""
import builtins
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import envelope_ui as ui
import codex_client as client

backend=ui.backend
transport=backend.transport
HELP='--model --config --output-schema --output-last-message --sandbox --ephemeral --skip-git-repo-check'


class RuntimeTests(unittest.TestCase):
    def invoke(self, folder, stdout='{"protocol":"KS_CHECKED_V09"}', stderr='', code=0):
        with patch.object(transport,'find_codex',return_value='fake-codex'), \
             patch.object(transport,'codex_environment',return_value=('offline-test-client',HELP)), \
             patch.object(transport,'run_text',return_value=SimpleNamespace(stdout=stdout,stderr=stderr,returncode=code)), \
             contextlib.redirect_stdout(io.StringIO()):
            return transport.execute_request('test','unchanged prompt',{}, {},
                lambda d:(isinstance(d,dict) and d.get('protocol')=='KS_CHECKED_V09',{}),folder)

    def assert_audited_error(self, folder, kind):
        post=json.loads((folder/'POST_ENVELOPE.json').read_text())
        self.assertEqual(post['error_kind'],kind)
        self.assertNotEqual(post['transport_status'],'READY_FOR_REVIEW')
        for name in ['REQUEST.txt','PRE_ENVELOPE.json','OUTPUT.schema.json',
                     'EXECUTION_POLICY.json','stdout.txt','stderr.txt','SUMMARY.txt',
                     'RUNTIME_DIAGNOSTIC.json','AUDIT_BUNDLE.zip']:
            self.assertTrue((folder/name).is_file(),name)
        self.assertEqual(json.loads((folder/'EXECUTION_POLICY.json').read_text())['automatic_retries'],0)
        return post

    def test_missing_codex_is_archived_without_exception(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'find_codex',return_value=None), \
             contextlib.redirect_stdout(io.StringIO()):
            folder=Path(td)/'missing'
            post,data,_=transport.execute_request('test','prompt',{}, {},lambda d:(True,{}),folder)
            self.assert_audited_error(folder,'CLIENT_NOT_FOUND')
            self.assertIsNone(post['codex_exit_code'])
            self.assertIsNone(data)

    def test_auth_failure_preserves_exit_and_raw_stderr(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'auth';raw='HTTP 401 Unauthorized: Missing bearer authentication'
            post,data,_=self.invoke(folder,stderr=raw,code=1)
            self.assert_audited_error(folder,'AUTHENTICATION')
            self.assertEqual(post['codex_exit_code'],1)
            self.assertEqual((folder/'stderr.txt').read_text(),raw)
            self.assertIsNone(data)

    def test_nonzero_process_never_accepts_even_valid_stdout(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'nonzero';post,data,_=self.invoke(folder,code=7)
            self.assert_audited_error(folder,'CLIENT_OR_PROVIDER_ERROR')
            self.assertEqual(post['codex_exit_code'],7)
            self.assertIsNone(data)

    def test_stdout_json_fallback_is_saved_and_hashed(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'stdout';post,data,_=self.invoke(folder)
            self.assertEqual(post['transport_status'],'READY_FOR_REVIEW')
            self.assertEqual(post['response_source'],'stdout')
            self.assertEqual(post['final_message_sha256'],transport.sha_file(folder/'FINAL_MESSAGE.txt'))
            self.assertEqual(data,json.loads((folder/'TRANSITION_OUTPUT.json').read_text()))

    def test_invalid_json_is_archived(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'invalid';self.invoke(folder,stdout='not json')
            self.assert_audited_error(folder,'RESPONSE_JSON')

    def test_wrong_protocol_never_reaches_ready(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'protocol';self.invoke(folder,stdout='{"protocol":"wrong"}')
            self.assert_audited_error(folder,'RESPONSE_PROTOCOL')

    def test_probe_timeout_is_archived(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'find_codex',return_value='fake'), \
             patch.object(transport,'codex_environment',side_effect=subprocess.TimeoutExpired('fake --version',20)), \
             contextlib.redirect_stdout(io.StringIO()):
            folder=Path(td)/'timeout'
            transport.execute_request('test','prompt',{}, {},lambda d:(True,{}),folder)
            self.assert_audited_error(folder,'CLIENT_PROBE_TIMEOUT')

    def test_client_probe_failure_has_saved_help(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'run_text',return_value=SimpleNamespace(stdout='',stderr='broken client',returncode=1)):
            with self.assertRaises(client.ClientError):
                transport.codex_environment('fake',Path(td))
            self.assertIn('broken client',(Path(td)/'codex_exec_help.txt').read_text())

    def test_missing_model_flag_does_not_silently_change_model(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'find_codex',return_value='fake'), \
             patch.object(transport,'codex_environment',return_value=('old','--config')), \
             contextlib.redirect_stdout(io.StringIO()):
            folder=Path(td)/'capability'
            transport.execute_request('test','prompt',{}, {},lambda d:(True,{}),folder)
            self.assert_audited_error(folder,'CLIENT_CAPABILITY')

    def test_real_subprocess_stdout_round_trip(self):
        command=[sys.executable,'-c','import sys; sys.stdin.read(); print(\'{"protocol":"KS_CHECKED_V09"}\')']
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'find_codex',return_value=sys.executable), \
             patch.object(transport,'codex_environment',return_value=('offline-test',HELP)), \
             patch.object(transport,'build_cmd',return_value=command), \
             contextlib.redirect_stdout(io.StringIO()):
            folder=Path(td)/'subprocess'
            post,data,_=transport.execute_request('test','prompt',{}, {},lambda d:(True,{}),folder)
            self.assertEqual(post['codex_exit_code'],0)
            self.assertEqual(post['transport_status'],'READY_FOR_REVIEW')
            self.assertEqual(data['protocol'],'KS_CHECKED_V09')

    def test_failed_transport_still_saves_task_ks_and_result(self):
        row=backend.rows()[0];ks=backend.read(ROOT/row['ks_file'])
        with tempfile.TemporaryDirectory() as td, \
             patch.object(transport,'find_codex',return_value=None), \
             contextlib.redirect_stdout(io.StringIO()):
            after,result=backend.trial(row,ks,Path(td))
            self.assertEqual(result['decision'],'EXECUTION_ERROR')
            self.assertEqual(after,ks)
            for name in ['TASK.txt','CURRENT_TASK.dspl','VISIBLE_KS.dspl','KS_AFTER.dspl','KSU_RESULT.json','FULL_TRACE.txt']:
                self.assertTrue((Path(td)/row['run_id']/name).is_file(),name)

    def test_rejection_status_preserves_stop_and_state(self):
        rows=backend.rows()[:2]
        def rejected(row,ks,parent):
            return ks,{'decision':'REJECT','reason':'local solution exists','admitted':[]}
        with tempfile.TemporaryDirectory() as td,patch.object(backend,'rows',return_value=rows), \
             patch.object(backend,'trial',side_effect=rejected) as trial, \
             contextlib.redirect_stdout(io.StringIO()):
            rc=backend.experiment('E1',output_root=Path(td))
            self.assertEqual(rc,4);self.assertEqual(trial.call_count,1)
            parent=next(Path(td).iterdir());status=json.loads((parent/'RUN_STATUS.json').read_text())
            self.assertEqual(status['status'],'STOPPED_AFTER_REJECTION')
            self.assertEqual(status['decisions'],{'REJECT':1})
            self.assertEqual(status['unattempted_run_ids'],[rows[1]['run_id']])
            self.assertEqual(json.loads((parent/'SUMMARY.json').read_text())[0]['proposer_status'],'REJECTED')

    def test_execution_error_has_distinct_code_and_status(self):
        rows=backend.rows()[:2]
        def failed(row,ks,parent):
            return ks,{'decision':'EXECUTION_ERROR','reason':'missing client','admitted':[]}
        with tempfile.TemporaryDirectory() as td,patch.object(backend,'rows',return_value=rows), \
             patch.object(backend,'trial',side_effect=failed),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(backend.experiment('E1',output_root=Path(td)),5)
            parent=next(Path(td).iterdir());status=json.loads((parent/'RUN_STATUS.json').read_text())
            self.assertEqual(status['status'],'EXECUTION_ERROR')
            record=json.loads((parent/rows[0]['run_id']/'KSU_RESULT.json').read_text())
            self.assertEqual(record['proposer_status'],'EXECUTION_ERROR')

    def test_spyder_returns_rejection_code_without_systemexit(self):
        with patch.object(builtins,'get_ipython',return_value=object(),create=True),patch.object(ui,'entry',return_value=4):
            self.assertEqual(ui.launch('E1'),4)

    def test_terminal_preserves_nonzero_exit_code(self):
        with patch.object(ui,'interactive_shell',return_value=False),patch.object(ui,'entry',return_value=4):
            with self.assertRaises(SystemExit) as exc:ui.launch('E1')
            self.assertEqual(exc.exception.code,4)

    def test_all_root_launchers_use_shared_ide_handling(self):
        count=0
        for path in ROOT.glob('*.py'):
            if path.name=='envelope_ui.py':continue
            if 'from envelope_ui import launch' not in path.read_text():continue
            with patch.object(ui,'launch',return_value=4) as launch:
                namespace=runpy.run_path(str(path),run_name='__main__')
                launch.assert_called_once();self.assertEqual(namespace['EXIT_CODE'],4)
            count+=1
        self.assertGreaterEqual(count,29)

    def test_spyder_ignores_editor_command_line_arguments(self):
        with patch.object(ui,'interactive_shell',return_value=True),patch.object(sys,'argv',['START_ENVELOPE.py','--wdir']), \
             patch.object(ui,'menu',return_value=0) as menu,patch.object(backend,'main') as cli:
            self.assertEqual(ui.entry(),0);menu.assert_called_once();cli.assert_not_called()

    def test_all_experiments_continue_independent_groups_after_rejection(self):
        with patch.object(backend,'experiment',side_effect=[4,0,0]) as run:
            self.assertEqual(backend.all_experiments(),4)
            self.assertEqual([x.args[0] for x in run.call_args_list],['E1','E2','E3'])

    def test_all_experiments_stop_after_transport_failure(self):
        with patch.object(backend,'experiment',return_value=5) as run:
            self.assertEqual(backend.all_experiments(),5);run.assert_called_once_with('E1')


class ClientDiscoveryTests(unittest.TestCase):
    def test_explicit_client_path_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix='p4 client ') as td:
            p=Path(td)/('codex.exe' if client.WINDOWS else 'codex');p.write_text('test');p.chmod(0o755)
            with patch.dict(os.environ,{client.OVERRIDE:str(p)},clear=False):
                self.assertEqual(client.locate_codex(),str(p.resolve()))

    def test_invalid_explicit_path_is_not_silently_ignored(self):
        with patch.dict(os.environ,{client.OVERRIDE:'/missing/p4-codex'},clear=False):
            with self.assertRaises(client.ClientError) as exc:client.locate_codex()
            self.assertEqual(exc.exception.kind,'CLIENT_PATH_INVALID')

    def test_windows_spyder_refreshes_npm_and_registry_paths(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);npm=base/'Roaming/npm';npm.mkdir(parents=True)
            (npm/'codex.cmd').write_text('test');(npm/'codex.cmd').chmod(0o755)
            with patch.object(client,'WINDOWS',True),patch.object(client,'registry_paths',return_value=[str(base/'extra')]), \
                 patch.dict(os.environ,{'PATH':'','APPDATA':str(base/'Roaming'),client.OVERRIDE:''},clear=False):
                self.assertEqual(Path(client.locate_codex()),npm/'codex.cmd')
                self.assertIn(str(base/'extra'),os.environ['PATH'])


if __name__=='__main__':unittest.main()
