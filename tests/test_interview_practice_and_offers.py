import copy
import json
import re
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from tools.toolkit.retests import apply_retest, guard_practice_stage, list_retests, practice_handoff
from tools.toolkit.state import handoff_summary, load_state, new_state, save_state, set_stage, upsert_record


EXAMPLES = Path(__file__).resolve().parents[1] / 'references' / 'examples'


class IndependentRetestTests(unittest.TestCase):
    def setUp(self):
        sample = (EXAMPLES / 'practice_first_funding_retest.md').read_text(encoding='utf-8')
        self.queue = json.loads(sample.split('```json\n', 1)[1].split('\n```', 1)[0])
        self.retest_id = self.queue['id']
        self.original_id = self.queue['original_observation_id']
        self.capability_id = self.queue['capability_id']
        self.original_prompt = re.search(r'^> (你在审核通过后随机。.*)$', sample, flags=re.M).group(1)
        self.state = new_state(goal='mock', mode='standalone')
        upsert_record(self.state, 'capability', {
            'id': self.capability_id, 'name': '实验与放量', 'assessment': 'provisional',
        })
        self.original = {
            'id': self.original_id,
            'kind': 'mock',
            'capability_ids': [self.capability_id],
            'assistance': 'independent',
            'excerpt': re.search(r'^> (全漏斗是从.*)$', sample, flags=re.M).group(1),
            'locator': 'TURN-2',
            'candidate_note': '复讲要把两种口径分开',
        }
        upsert_record(self.state, 'observation', self.original)
        upsert_record(self.state, 'capability', {
            'id': self.capability_id, 'observation_ids': [self.original_id],
        })
        self.answer = {
            'action': 'answer',
            'id': self.retest_id,
            'observation_id': 'OBS-FUND-02',
            'excerpt': re.search(r'^> (我先改首页卡片.*)$', sample, flags=re.M).group(1),
            'locator': 'TURN-7',
            'quality': 'developing',
            'feedback': '分母和时间已一致，护栏阈值仍待练习。',
        }

    def test_each_target_and_round_keeps_its_own_pending_retest(self):
        for target, role in (('T1', '增长产品'), ('T2', '产品运营')):
            upsert_record(self.state, 'target', {'id': target, 'role': role, 'active': True})
        for target, prompt in (('T1', '增长原问题？'), ('T2', '运营原问题？')):
            apply_retest(self.state, {**self.queue, 'id': f'exercise-{target}',
                                     'target_id': target, 'round_id': 'round-1',
                                     'prompt': prompt})
            apply_retest(self.state, {'action': 'start', 'id': f'exercise-{target}'})
        with self.assertRaisesRegex(ValueError, 'resume artifact for this target'):
            apply_retest(self.state, {**self.queue, 'id': 'unknown-resume',
                                     'target_id': 'T1', 'resume_version_id': 'V1'})
        self.assertEqual(practice_handoff(self.state)['pending_question'], '运营原问题？')
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / 'toolkit-state.json'
            save_state(filename, self.state)
            resumed = load_state(filename)
        upsert_record(resumed, 'target', {'id': 'T1', 'active': True})
        result = practice_handoff(resumed)
        self.assertEqual(result['pending_question'], '增长原问题？')
        self.assertEqual(result['pending_retests'][0]['round_id'], 'round-1')
        apply_retest(resumed, {**self.answer, 'id': 'exercise-T1'})
        self.assertEqual(resumed['observations'][self.answer['observation_id']]['target_id'], 'T1')
        upsert_record(resumed, 'target', {'id': 'T2', 'active': True})
        self.assertEqual(practice_handoff(resumed)['pending_question'], '运营原问题？')

    def test_scoped_exercises_do_not_overwrite_a_legacy_pending_question(self):
        upsert_record(self.state, 'target', {'id': 'T1', 'role': '增长产品', 'active': True})
        set_stage(self.state, 'practice', 'waiting_for_user', pending_question=self.original_prompt)
        for round_id in ('first', 'second'):
            apply_retest(self.state, {**self.queue, 'id': round_id, 'target_id': 'T1', 'round_id': round_id})
            apply_retest(self.state, {'action': 'start', 'id': round_id})
        projection = practice_handoff(self.state)
        self.assertIsNone(projection['pending_question'])
        self.assertEqual([item['round_id'] for item in projection['pending_retests']], ['first', 'second'])
        self.assertEqual(self.state['workflow']['stages']['practice']['pending_question'], self.original_prompt)
        apply_retest(self.state, {'action': 'withdraw', 'id': 'first', 'reason': '换轮次'})
        self.assertEqual(practice_handoff(self.state)['pending_question'], self.queue['prompt'])

    def test_restart_original_question_then_independent_changed_constraint(self):
        set_stage(self.state, 'practice', 'waiting_for_user', pending_question=self.original_prompt)
        self.assertEqual(apply_retest(self.state, self.queue)['status'], 'queued')
        backup = copy.deepcopy(self.state)
        with self.assertRaisesRegex(ValueError, 'current pending practice question'):
            apply_retest(self.state, {'action': 'start', 'id': self.retest_id})
        self.assertEqual(self.state, backup)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'toolkit-state.json'
            save_state(path, self.state)
            resumed = load_state(path)
            self.assertEqual(handoff_summary(resumed)['pending_question'], self.original_prompt)
            self.assertEqual(len(resumed['observations']), 1)
            set_stage(resumed, 'practice', 'completed', 'Resolved follow-up after coaching')
            started = apply_retest(resumed, {'action': 'start', 'id': self.retest_id})
            self.assertEqual(started['status'], 'waiting_for_user')
            save_state(path, resumed)
            resumed = load_state(path)
            self.assertEqual(handoff_summary(resumed)['pending_question'], self.queue['prompt'])
            self.assertEqual(list_retests(resumed)[0]['status'], 'waiting_for_user')
            self.assertNotIn('response_observation_id', list_retests(resumed)[0])
            with self.assertRaisesRegex(ValueError, 'excerpt must be nonempty'):
                apply_retest(resumed, {**self.answer, 'excerpt': ' '})
            self.assertEqual(len(resumed['observations']), 1)
            result = apply_retest(resumed, self.answer)
            self.assertEqual(result['status'], 'assessed')
            self.assertIsNone(handoff_summary(resumed)['pending_question'])
            self.assertEqual(resumed['observations']['OBS-FUND-02']['excerpt'], self.answer['excerpt'])
            self.assertEqual(resumed['observations']['OBS-FUND-02']['quality'], 'developing')
            self.assertEqual(resumed['capabilities'][self.capability_id]['assessment'], 'provisional')
            self.assertEqual(resumed['capabilities'][self.capability_id]['observation_ids'], [self.original_id, 'OBS-FUND-02'])
            self.assertEqual({k: resumed['observations'][self.original_id][k] for k in self.original}, self.original)
            before_retry = copy.deepcopy(resumed)
            self.assertEqual(apply_retest(resumed, self.answer), result)
            self.assertEqual(resumed, before_retry)

    def test_assistance_persists_and_cannot_be_downgraded(self):
        apply_retest(self.state, self.queue)
        apply_retest(self.state, {'action': 'start', 'id': self.retest_id})
        apply_retest(self.state, {'action': 'assist', 'id': self.retest_id, 'assistance': 'demonstrated'})
        apply_retest(self.state, {'action': 'assist', 'id': self.retest_id, 'assistance': 'prompted'})
        aid = list_retests(self.state)[0]
        self.assertEqual(aid['assistance'], 'demonstrated')
        self.assertEqual(aid['status'], 'waiting_for_user')
        result = apply_retest(self.state, {**self.answer, 'assistance': 'independent'})
        self.assertEqual(result['status'], 'assisted')
        self.assertEqual(self.state['observations'][result['response_observation_id']]['assistance'], 'demonstrated')

    def test_guard_preserves_active_question_until_user_resolution(self):
        apply_retest(self.state, self.queue)
        apply_retest(self.state, {'action': 'start', 'id': self.retest_id})
        with self.assertRaisesRegex(ValueError, 'answer or withdraw'):
            guard_practice_stage(self.state, 'practice', 'completed', None)
        with self.assertRaisesRegex(ValueError, 'answer or withdraw'):
            guard_practice_stage(self.state, 'practice', 'waiting_for_user', 'Substitute question')
        guard_practice_stage(self.state, 'practice', 'in_progress', None)
        set_stage(self.state, 'practice', 'in_progress', 'Paused')
        self.assertEqual(handoff_summary(self.state)['pending_question'], self.queue['prompt'])
        result = apply_retest(self.state, {'action': 'withdraw', 'id': self.retest_id, 'reason': 'Candidate skipped'})
        self.assertEqual(result['status'], 'skipped')
        self.assertEqual(len(self.state['observations']), 1)
        self.assertIsNone(handoff_summary(self.state)['pending_question'])


class WorkedExampleTests(unittest.TestCase):
    def test_transcript_references_and_literal_answer_quotes(self):
        original = (EXAMPLES / 'review_long_transcript_input.md').read_text(encoding='utf-8')
        debrief = (EXAMPLES / 'review_long_transcript_debrief.md').read_text(encoding='utf-8')
        turns = dict(re.findall(r'^- (T\d+) (.+)$', original, re.M))
        ids = re.findall(r'^\| ([QR]\d+) \|', debrief, re.M)
        self.assertEqual(ids, [f'Q{i:02}' for i in range(1, 27)] + ['R01', 'R02'])
        self.assertEqual(set(re.findall(r'\bT\d+\b', debrief)), set(turns))
        for row in debrief.splitlines():
            if not re.match(r'^\| [QR]\d+ \|', row):
                continue
            answer_cell = row.split('|')[4]
            answer_turns = re.findall(r'\bT\d+\b', answer_cell)
            for excerpt in re.findall('「(.*?)」', answer_cell):
                self.assertTrue(any(excerpt in turns[turn] for turn in answer_turns), (row, excerpt))
        self.assertIn('T45 作为共同未归属片段', debrief)
        self.assertIn('T21 与 Q13 关联但说话人无法确认', debrief)

    def test_offer_years_cash_timing_exit_and_recurring_threshold(self):
        sample = (EXAMPLES / 'offer_multiyear_negotiation.md').read_text(encoding='utf-8')
        fx = Decimal('0.90')
        self.assertIn('1 HKD = 0.90 CNY', sample)
        rows = [row.split('|')[1:-1] for row in sample.splitlines() if re.match(r'^\| [AB] Y[1-4] ', row)]
        self.assertEqual(len(rows), 8)
        totals = {}
        for rows_for_offer, name, monthly, bonus, sign, middle_clawback in [
            (rows[:4], 'A', 30, 60, 30, 0), (rows[4:], 'B', 33, 99, 80, 40),
        ]:
            shown_zero, shown_earned, shown_received = [], [], []
            for i, row in enumerate(rows_for_offer):
                _, fixed, target, bonus_sign, clawback, equity, zero, earned, received = [cell.strip() for cell in row]
                expected_sign = sign if i == 0 else 0
                self.assertEqual(int(fixed), monthly * 12)
                self.assertEqual(int(target), bonus)
                self.assertEqual(int(bonus_sign), expected_sign)
                self.assertEqual(int(clawback), middle_clawback if i == 0 else 0)
                self.assertEqual(equity, '无' if name == 'A' else '未知')
                self.assertEqual(int(zero), monthly * 12 + expected_sign)
                self.assertEqual(int(earned), int(zero) + bonus)
                self.assertEqual(int(received), int(zero) + (0 if i == 0 else bonus))
                shown_zero.append(int(zero))
                shown_earned.append(int(earned))
                shown_received.append(int(received))
            totals[name] = [sum(shown_zero), sum(shown_earned), sum(shown_received), monthly * 8, monthly * 18 + sign - middle_clawback]
        for a, b in zip(totals['A'], totals['B']):
            self.assertIn(f'| {a:,} | {b:,} | {b * fx:,.1f} |', sample)
        self.assertEqual(Decimal('420') + 40 - Decimal('495') * fx, Decimal('14.5'))
        self.assertGreaterEqual((Decimal(405) + 99 + 8) * fx, Decimal(460))
        self.assertLess((Decimal(405) + 99 + 7) * fx, Decimal(460))
        self.assertIn('460.8 千 CNY', sample)


if __name__ == '__main__':
    unittest.main()
