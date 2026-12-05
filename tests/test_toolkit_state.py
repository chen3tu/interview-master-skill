import copy
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from tools.toolkit.state import new_state, validate_state, load_state, save_state, upsert_record, register_source, set_stage, next_action


class StateTests(unittest.TestCase):
    def source(self, state):
        register_source(state, {'id': 'S1', 'sha256': 'a' * 64, 'kind': 'material', 'path': '需求.docx'})

    def fact(self, state):
        self.source(state)
        upsert_record(state, 'fact', {'id': 'F1', 'text': '负责需求', 'status': 'confirmed',
                                      'source_ids': ['S1'], 'locator': 'paragraph 1', 'quote': '负责需求'})

    def final_artifact(self, state, **record):
        upsert_record(state, 'artifact', {'id': 'A1', 'status': 'complete', 'fact_ids': ['F1'],
            'claim_audit': {'document_sha256': 'b' * 64, 'coverage_reviewed': True, 'claims': [
                {'text': '负责需求', 'category': 'action', 'verdict': 'supported', 'fact_ids': ['F1']}]},
            **record})

    def test_known_target_starts_preparation_and_narrow_tasks_go_direct(self):
        s = new_state(target='Acme PM')
        self.assertEqual(next_action(s)['stage'], 'preparation')
        self.assertEqual(next_action(new_state(goal='mock'))['stage'], 'practice')
        self.assertEqual(next_action(new_state(goal='review'))['stage'], 'review')
        self.assertEqual(next_action(new_state(goal='offer'))['stage'], 'offer')

    def test_inventory_does_not_require_a_target(self):
        s = new_state(goal='inventory', mode='standalone')
        self.assertEqual(validate_state(s), [])
        self.assertEqual(next_action(s)['stage'], 'inventory')
        set_stage(s, 'inventory', 'completed', 'delivered inventory')
        self.assertTrue(next_action(s)['done'])

    def test_standalone_prepare_starts_requested_task_without_target(self):
        s = new_state(goal='prepare', mode='standalone')
        self.assertEqual(next_action(s)['stage'], 'preparation')
        set_stage(s, 'preparation', 'completed', 'usable draft delivered')
        self.assertTrue(next_action(s)['done'])

    def test_workflow_skips_direction_when_target_exists_and_stops_exploration(self):
        s = new_state(target='PM')
        set_stage(s, 'inventory', 'completed', 'inventory delivered')
        self.assertEqual(next_action(s)['stage'], 'preparation')
        s = new_state(goal='explore')
        set_stage(s, 'direction', 'completed', 'options delivered; choice is pending')
        self.assertEqual(next_action(s)['stage'], 'target')
        self.assertTrue(next_action(s)['needs_user'])
        for goal in ('review', 'offer'):
            self.assertFalse(next_action(new_state(goal=goal))['needs_user'])

    def test_source_reclassification_invalidates_dependents(self):
        s = new_state()
        self.fact(s)
        self.final_artifact(s, kind='resume', path='resume.md')
        register_source(s, {'id': 'S1', 'sha256': 'a' * 64, 'kind': 'resume'})
        self.assertTrue(s['facts']['F1']['needs_review'])
        self.assertEqual(s['artifacts']['A1']['status'], 'stale')
        # Reclassifying the only source as generated is rejected transactionally.
        before = copy.deepcopy(s)
        with self.assertRaises(ValueError):
            register_source(s, {'id': 'S1', 'kind': 'generated'})
        self.assertEqual(s, before)

    def test_malformed_nested_records_return_validation_errors(self):
        mutations = [
            lambda s: s['workflow'].update(goal=[]),
            lambda s: s.update(events=None),
            lambda s: s['facts'].update(F1={'id': 'F1', 'status': [], 'text': 'x'}),
            lambda s: s['facts'].update(F1={'id': 'F1', 'status': 'unknown', 'text': 'x', 'project_id': []}),
            lambda s: s['observations'].update(O1={'id': 'O1', 'assistance': 'independent', 'kind': 'practice', 'excerpt': 'x', 'capability_ids': None}),
            lambda s: s['artifacts'].update(A1={'id': 'A1', 'kind': 'resume', 'status': 'complete', 'path': 'resume.md', 'attributed_fact_ids': None}),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                s = new_state()
                mutate(s)
                self.assertTrue(validate_state(s))

    def test_target_selection_reuses_facts_without_blending_target_outputs(self):
        s = new_state()
        self.fact(s)
        upsert_record(s, 'target', {'id': 'T1', 'role': 'PM', 'active': True})
        self.assertEqual(s['workflow']['target'], 'T1')
        self.final_artifact(s, kind='resume', path='T1/resume.md', target_id='T1')
        upsert_record(s, 'target', {'id': 'T2', 'role': 'Operations', 'active': True})
        self.assertFalse(s['targets']['T1']['active'])
        self.assertEqual(s['artifacts']['A1']['status'], 'complete')
        upsert_record(s, 'target', {'id': 'T1', 'role': 'Senior PM'})
        self.assertEqual(s['artifacts']['A1']['status'], 'stale')
        self.assertFalse(s['facts']['F1'].get('needs_review', False))

    def test_partial_user_statement_update_rehashes_content(self):
        s = new_state()
        register_source(s, {'id': 'U1', 'kind': 'user_statement', 'text': 'participated'})
        old = s['sources']['U1']['sha256']
        register_source(s, {'id': 'U1', 'text': 'owned requirements only'})
        self.assertNotEqual(old, s['sources']['U1']['sha256'])
        self.assertEqual(len(s['sources']['U1']['versions']), 1)

    def test_arbitrary_stage_entry_and_wait_are_resumable(self):
        s = new_state(goal='explore')
        set_stage(s, 'practice', 'waiting_for_user', 'await actual answer')
        self.assertEqual(next_action(s)['stage'], 'practice')
        self.assertTrue(next_action(s)['needs_user'])

    def test_invalid_updates_are_transactional(self):
        s = new_state()
        before = copy.deepcopy(s)
        with self.assertRaises(ValueError):
            upsert_record(s, 'fact', {'id': 'F1', 'text': 'made up', 'status': 'confirmed', 'source_ids': ['missing']})
        self.assertEqual(s, before)

    def test_source_or_fact_changes_mark_dependents_stale(self):
        s = new_state()
        self.fact(s)
        upsert_record(s, 'capability', {'id': 'K1', 'name': '需求分析', 'fact_ids': ['F1'], 'assessment': 'provisional'})
        self.final_artifact(s, kind='spoken_answer', path='answers/a.md')
        register_source(s, {'id': 'S1', 'sha256': 'b' * 64, 'kind': 'material', 'path': '需求.docx'})
        self.assertTrue(s['facts']['F1']['needs_review'])
        self.assertTrue(s['capabilities']['K1']['needs_review'])
        self.assertEqual(s['artifacts']['A1']['status'], 'stale')
        self.assertEqual(s['facts']['F1']['status'], 'confirmed')

    def test_hypothetical_fact_cannot_enter_final_historical_answer(self):
        s = new_state()
        upsert_record(s, 'fact', {'id': 'F1', 'text': 'synthetic lift', 'status': 'hypothetical', 'source_ids': []})
        with self.assertRaises(ValueError):
            upsert_record(s, 'artifact', {'id': 'A1', 'kind': 'resume', 'fact_ids': ['F1'], 'status': 'complete', 'path': 'resume.md'})
        upsert_record(s, 'artifact', {'id': 'A2', 'kind': 'teaching_sample', 'fact_ids': ['F1'], 'status': 'complete', 'path': 'sample.md'})

    def test_assisted_observation_is_not_independent_capability_proof(self):
        s = new_state()
        upsert_record(s, 'capability', {'id': 'K1', 'name': 'analysis', 'fact_ids': [], 'assessment': 'provisional'})
        upsert_record(s, 'observation', {'id': 'O1', 'kind': 'practice', 'capability_ids': ['K1'], 'assistance': 'demonstrated', 'excerpt': 'repeated model answer'})
        with self.assertRaises(ValueError):
            upsert_record(s, 'capability', {'id': 'K1', 'assessment': 'observed', 'observation_ids': ['O1']})

    def test_atomic_roundtrip_and_symlink_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'state.json'
            s = new_state()
            save_state(p, s)
            self.assertEqual(load_state(p), s)
            other = Path(d) / 'alias.json'
            other.symlink_to(p)
            with self.assertRaises(ValueError):
                save_state(other, s)

    def test_oversized_save_does_not_replace_existing_state(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'state.json'
            s = new_state()
            save_state(p, s)
            before = p.read_bytes()
            with patch('tools.toolkit.state.MAX_STATE_BYTES', 10), self.assertRaises(ValueError):
                save_state(p, s)
            self.assertEqual(p.read_bytes(), before)

    def test_invalid_goal_or_stage_and_unsafe_artifact_path_are_rejected(self):
        with self.assertRaises(ValueError):
            new_state(goal='invent')
        s = new_state()
        with self.assertRaises(ValueError):
            set_stage(s, 'hidden', 'completed')
        with self.assertRaises(ValueError):
            upsert_record(s, 'artifact', {'id': 'A1', 'kind': 'notes', 'path': '../../private', 'status': 'draft'})


if __name__ == '__main__':
    unittest.main()
