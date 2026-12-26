"""Archive replay detects changes and performs no model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import REPLAY_RUN as replay_tool
from test_checked import source,response,padded,ROWS


class ArchiveReplayTests(unittest.TestCase):
    def fixture(self,root):
        backend=replay_tool.backend
        ks,task,tid=source('01');data=padded(response(ks,task,tid,'01'))
        actual=backend.gate(ROWS['01'],ks,data)
        record={k:v for k,v in actual.items() if k!='ks_after'}
        record.update(episode_controls=backend.policy(ROWS['01']),
                      ks_before_sha256=backend.ksu.digest(ks),
                      ks_after_sha256=backend.ksu.digest(actual['ks_after']))
        folder=root/'01';folder.mkdir()
        for name,value in [('CURRENT_TASK.dspl',task),('VISIBLE_KS.dspl',ks),('KS_AFTER.dspl',actual['ks_after'])]:
            (folder/name).write_text(value,encoding='utf-8')
        for name,value in [('KSU_RESULT.json',record),('TRANSITION_OUTPUT.json',data)]:
            (folder/name).write_text(json.dumps(value),encoding='utf-8')
        return folder

    def test_episode_folder_replays_without_codex(self):
        with tempfile.TemporaryDirectory() as td,patch.object(replay_tool.backend.transport,'execute_request') as invoke:
            folder=self.fixture(Path(td));results=replay_tool.replay(folder)
            self.assertEqual(len(results),1);self.assertTrue(results[0]['matches'])
            invoke.assert_not_called()

    def test_changed_recorded_decision_is_detected_and_not_repaired(self):
        with tempfile.TemporaryDirectory() as td:
            folder=self.fixture(Path(td));file=folder/'KSU_RESULT.json'
            saved=json.loads(file.read_text());saved['decision']='REJECT';file.write_text(json.dumps(saved))
            before=file.read_bytes();result=replay_tool.replay(folder)[0]
            self.assertFalse(result['matches']);self.assertFalse(result['checks']['decision'])
            self.assertEqual(file.read_bytes(),before)

    def test_changed_archived_controls_are_not_silently_replaced(self):
        with tempfile.TemporaryDirectory() as td:
            folder=self.fixture(Path(td));file=folder/'KSU_RESULT.json'
            saved=json.loads(file.read_text());saved['episode_controls']['insertion_allowed']=False
            file.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError,'controls differ'):replay_tool.replay(folder)

    def test_incomplete_archive_is_reported(self):
        with tempfile.TemporaryDirectory() as td:
            folder=self.fixture(Path(td));(folder/'TRANSITION_OUTPUT.json').unlink()
            with self.assertRaisesRegex(ValueError,'Incomplete'):replay_tool.replay(folder)


if __name__=='__main__':unittest.main()
