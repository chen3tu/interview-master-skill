import json
from pathlib import Path
import tempfile
import unittest

from tools.toolkit.state import load_state, new_state, register_source, upsert_record


class ClaimAuditTests(unittest.TestCase):
    def setUp(self):
        self.state = new_state()
        register_source(self.state, {'id': 'S1', 'kind': 'material', 'sha256': 'a' * 64,
            'segments': [{'locator': 'xlsx:数据!C6', 'text': '17%'}]})
        upsert_record(self.state, 'fact', {'id': 'F1', 'status': 'confirmed',
            'text': '实绩17%', 'source_ids': ['S1'], 'locator': 'xlsx:数据!C6'})
        self.artifact = {'id': 'A1', 'kind': 'spoken_answer', 'status': 'complete',
                         'path': 'answer.md', 'fact_ids': ['F1']}
        self.audit = {'document_sha256': 'b' * 64, 'coverage_reviewed': True,
                      'claims': [{'text': '实绩17%', 'category': 'result', 'verdict': 'supported', 'fact_ids': ['F1']}]}

    def test_historical_completion_requires_review_even_with_some_fact_ids(self):
        for ids in ([], ['F1']):
            with self.subTest(facts=ids), self.assertRaisesRegex(ValueError, 'claim audit'):
                upsert_record(self.state, 'artifact', {**self.artifact, 'fact_ids': ids})
        upsert_record(self.state, 'artifact', {**self.artifact, 'status': 'draft'})
        upsert_record(self.state, 'artifact', {'id': 'A1', 'status': 'complete', 'claim_audit': self.audit})
        self.assertEqual(self.state['artifacts']['A1']['status'], 'complete')

    def test_conflict_is_usable_in_draft_only_and_audit_requires_location(self):
        self.audit['claims'][0]['verdict'] = 'conflict'
        record = {**self.artifact, 'claim_audit': self.audit}
        upsert_record(self.state, 'artifact', {**record, 'status': 'draft'})
        with self.assertRaisesRegex(ValueError, 'supported'):
            upsert_record(self.state, 'artifact', record)
        self.audit['claims'][0]['verdict'] = 'supported'
        upsert_record(self.state, 'fact', {'id': 'F1', 'locator': 'xlsx:数据!C99'})
        with self.assertRaisesRegex(ValueError, 'source location'):
            upsert_record(self.state, 'artifact', record)

    def test_legacy_historical_complete_is_loaded_for_review_without_writing(self):
        self.state['artifacts']['A1'] = self.artifact
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'toolkit-state.json'
            path.write_text(json.dumps(self.state))
            before = path.read_bytes()
            reloaded = load_state(path)
            self.assertEqual(reloaded['artifacts']['A1']['status'], 'draft')
            self.assertTrue(reloaded['artifacts']['A1']['legacy_review_required'])
            self.assertEqual(path.read_bytes(), before)

    def test_stale_history_requires_an_explicit_new_review_to_reopen(self):
        upsert_record(self.state, 'artifact', {**self.artifact, 'claim_audit': self.audit})
        register_source(self.state, {'id': 'S1', 'sha256': 'c' * 64})
        upsert_record(self.state, 'fact', {'id': 'F1', 'needs_review': False})
        with self.assertRaisesRegex(ValueError, 'fresh claim audit'):
            upsert_record(self.state, 'artifact', {'id': 'A1', 'status': 'complete'})


if __name__ == '__main__':
    unittest.main()
