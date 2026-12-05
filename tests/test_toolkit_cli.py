import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'tools' / 'interview_toolkit.py'


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / 'candidate'

    def run_cli(self, *args, ok=True):
        proc = subprocess.run([sys.executable, str(CLI), *map(str, args)], text=True, capture_output=True)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertNotEqual(proc.returncode, 0)
        return proc

    def record(self, kind, record, ok=True):
        p = self.root / 'record.json'
        p.write_text(json.dumps(record, ensure_ascii=False))
        return self.run_cli('record', '--workspace', self.workspace, '--kind', kind, '--input', p, ok=ok)

    def register_spoken_answer(self, path, claim, body=None):
        target = self.workspace / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body or claim, encoding='utf-8')
        return self.record('artifact', {'id': 'A1', 'kind': 'spoken_answer', 'path': path,
            'status': 'complete', 'fact_ids': ['F1'], 'claim_audit': {
                'coverage_reviewed': True, 'document_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                'claims': [{'text': claim, 'category': 'result', 'verdict': 'supported', 'fact_ids': ['F1']}]}})

    def test_ingest_records_and_resume_preserve_evidence_and_mark_updates(self):
        self.run_cli('init', '--workspace', self.workspace, '--goal', 'inventory', '--mode', 'standalone')
        p = self.root / '活动.csv'
        p.write_text('metric,value\nconversion,17\n')
        report = self.run_cli('ingest', '--workspace', self.workspace, p)
        source = report['materials'][0]['source_id']
        self.record('fact', {'id': 'F1', 'text': 'observed conversion 17', 'status': 'confirmed',
                             'source_ids': [source], 'locator': 'csv:R2C2'})
        self.register_spoken_answer('answers/a.md', 'observed conversion 17')
        p.write_text('metric,value\nconversion,16.5\n')
        self.run_cli('ingest', '--workspace', self.workspace, p)
        status = self.run_cli('status', '--workspace', self.workspace)
        self.assertIn('A1', status['stale_artifacts'])
        self.assertIn('F1', status['needs_review_facts'])
        self.assertTrue(self.run_cli('validate', '--workspace', self.workspace)['valid'])
        before = (self.workspace / 'toolkit-state.json').read_bytes()
        self.run_cli('init', '--workspace', self.workspace, ok=False)
        self.assertEqual((self.workspace / 'toolkit-state.json').read_bytes(), before)

    def test_direct_mock_wait_and_unknown_historical_claim_rejection(self):
        self.run_cli('init', '--workspace', self.workspace, '--goal', 'mock')
        out = self.run_cli('stage', '--workspace', self.workspace, '--stage', 'practice', '--status', 'waiting_for_user', '--reason', 'actual answer pending')
        self.assertTrue(out['next_action']['needs_user'])
        self.record('fact', {'id': 'F1', 'text': 'unknown lift', 'status': 'unknown', 'source_ids': []})
        self.record('artifact', {'id': 'A1', 'kind': 'resume', 'fact_ids': ['F1'], 'path': 'resume.md', 'status': 'complete'}, ok=False)
        self.assertNotIn('A1', self.run_cli('status', '--workspace', self.workspace)['stale_artifacts'])

    def test_workspace_inside_installed_payload_is_rejected(self):
        result = self.run_cli('init', '--workspace', ROOT / 'references' / 'user-data', ok=False)
        self.assertIn('outside the installed Skill', result.stderr)

    def test_partial_document_does_not_report_complete_ingestion(self):
        self.run_cli('init', '--workspace', self.workspace)
        p = self.root / 'partial.docx'
        with zipfile.ZipFile(p, 'w') as z:
            z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>')
            z.writestr('word/header1.xml', '<header/>')
        out = self.run_cli('ingest', '--workspace', self.workspace, p)
        self.assertFalse(out['complete'])
        self.assertTrue(out['materials'][0]['warnings'])

    def test_handoff_identifies_changed_fact_and_current_cell_without_rewriting_files(self):
        self.run_cli('init', '--workspace', self.workspace, '--target', '增长产品')
        p = self.root / '活动.csv'
        p.write_text('conversion,17\n')
        source = self.run_cli('ingest', '--workspace', self.workspace, p)['materials'][0]['source_id']
        self.record('fact', {'id': 'F1', 'text': '观察转化率17%', 'status': 'confirmed', 'source_ids': [source], 'locator': 'csv:R1C2'})
        self.register_spoken_answer('answer.md', '17%', '原文 17%。用户备注：渠道有变化。')
        self.record('artifact', {'id': 'A2', 'kind': 'notes', 'path': 'notes.md', 'status': 'complete'})
        answer = self.workspace / 'answer.md'
        p.write_text('conversion,16.8\n')
        self.run_cli('ingest', '--workspace', self.workspace, p)
        state_file = self.workspace / 'toolkit-state.json'
        before = state_file.read_bytes()
        handoff = self.run_cli('handoff', '--workspace', self.workspace)
        self.assertEqual(handoff['review_facts'][0]['text'], '观察转化率17%')
        evidence = handoff['review_facts'][0]['sources'][0]
        self.assertEqual(evidence['current_segment']['text'], '16.8')
        self.assertNotEqual(evidence['sha256'], evidence['previous_sha256'])
        self.assertEqual([r['id'] for r in handoff['affected_artifacts']], ['A1'])
        self.assertEqual(answer.read_text(), '原文 17%。用户备注：渠道有变化。')
        self.assertEqual(state_file.read_bytes(), before)

    def test_handoff_recovers_the_same_pending_question_in_another_process(self):
        self.run_cli('init', '--workspace', self.workspace, '--goal', 'mock')
        question = '奖励预算取消后，你会改哪里？'
        self.run_cli('stage', '--workspace', self.workspace, '--stage', 'practice', '--status', 'waiting_for_user', '--pending-question', question)
        after = self.run_cli('handoff', '--workspace', self.workspace)
        self.assertEqual(after['pending_question'], question)
        self.assertTrue(after['next_action']['needs_user'])
        self.run_cli('stage', '--workspace', self.workspace, '--stage', 'practice', '--status', 'completed')
        self.assertIsNone(self.run_cli('handoff', '--workspace', self.workspace)['pending_question'])

    def test_complete_audit_is_bound_to_exact_artifact_and_detects_later_edit(self):
        self.run_cli('init', '--workspace', self.workspace)
        self.record('source', {'id': 'S1', 'kind': 'user_statement', 'text': '我负责状态页'})
        self.record('fact', {'id': 'F1', 'status': 'confirmed', 'text': '负责状态页', 'source_ids': ['S1']})
        path = self.workspace / 'answer.md'
        path.write_text('我负责状态页。')
        record = {'id': 'A1', 'kind': 'spoken_answer', 'status': 'complete',
                  'path': path.name, 'fact_ids': ['F1'],
                  'claim_audit': {'coverage_reviewed': True, 'document_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                  'claims': [{'text': '我主导全链路', 'category': 'role',
                                              'verdict': 'supported', 'fact_ids': ['F1']}]}}
        rejected = self.record('artifact', record, ok=False)
        self.assertIn('not present', rejected.stderr)
        record['claim_audit']['claims'][0]['text'] = '我负责状态页'
        self.record('artifact', record)
        audit = self.run_cli('audit', '--workspace', self.workspace, '--artifact', 'A1')
        self.assertTrue(audit['document_matches'])
        self.assertEqual(audit['claims'][0]['sources'][0]['excerpt'], '我负责状态页')
        path.write_text('我负责状态页。\n用户新增的一段。')
        audit = self.run_cli('audit', '--workspace', self.workspace, '--artifact', 'A1')
        self.assertFalse(audit['document_matches'])
        self.assertIn('content changed', self.run_cli('validate', '--workspace', self.workspace, ok=False).stderr)
        self.assertIn('用户新增', path.read_text())

    def test_inventory_distinguishes_two_projects_and_renamed_revisions(self):
        self.run_cli('init', '--workspace', self.workspace, '--goal', 'inventory')
        for project in ('P1', 'P2'):
            self.record('project', {'id': project, 'name': project})
        ids = {}
        for project, value in (('P1', '17%'), ('P2', '8%')):
            path = self.root / project / '漏斗.csv'
            path.parent.mkdir()
            path.write_text(f'首入金率,{value}\n')
            ids[project] = self.run_cli('ingest', '--workspace', self.workspace, '--project', project, path)['materials'][0]['source_id']
            self.record('fact', {'id': 'F'+project, 'text': f'首入金率{value}', 'status': 'confirmed',
                                 'project_id': project, 'source_ids': [ids[project]], 'locator': 'csv:R1C2'})
            self.record('artifact', {'id': 'A'+project, 'kind': 'notes', 'status': 'complete',
                                     'path': f'{project}.md', 'fact_ids': ['F'+project]})
        self.record('fact', {'id': 'F_conflict', 'text': '口径未对齐', 'status': 'conflict',
                             'project_id': 'P1', 'source_ids': [ids['P1']]})
        changed = self.root / 'P1' / '漏斗-修订.csv'
        changed.write_text('首入金率,16.8%\n')
        self.run_cli('stage', '--workspace', self.workspace, '--stage', 'practice', '--status', 'waiting_for_user',
                     '--pending-question', '原问题？')
        self.run_cli('ingest', '--workspace', self.workspace, '--replace-source', ids['P1'], changed)
        old = self.root / 'P1' / '漏斗.csv'
        rejected = self.run_cli('ingest', '--workspace', self.workspace, old, ok=False)
        self.assertIn('previously registered', rejected.stderr)
        snapshot = self.run_cli('inventory', '--workspace', self.workspace)
        self.assertEqual(snapshot['projects'][0]['source_ids'], [ids['P1']])
        self.assertEqual(snapshot['projects'][1]['source_ids'], [ids['P2']])
        self.assertEqual([f['id'] for f in snapshot['conflicts']], ['F_conflict'])
        self.assertEqual([a['id'] for a in snapshot['revision_preview']['affected_artifacts']], ['AP1'])
        self.assertEqual(snapshot['revision_preview']['pending_question'], '原问题？')

    def test_metrics_and_unsupported_material_do_not_claim_success(self):
        p = self.root / 'metric.json'
        p.write_text(json.dumps({'baseline': 15, 'result': 17, 'change_type': 'percentage_points', 'displayed_change': 2}))
        self.assertTrue(self.run_cli('metrics', '--input', p)['valid'])
        self.run_cli('init', '--workspace', self.workspace)
        old = self.root / 'old.xls'
        old.write_bytes(b'legacy')
        result = self.run_cli('ingest', '--workspace', self.workspace, old)
        self.assertEqual(result['materials'][0]['status'], 'unsupported')


if __name__ == '__main__':
    unittest.main()
