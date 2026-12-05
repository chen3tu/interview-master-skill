#!/usr/bin/env python3
"""Synthetic CLI integration example, not a model behavior evaluation."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / 'tools' / 'interview_toolkit.py'


def run(output):
    checks = []
    with tempfile.TemporaryDirectory(prefix='interview-toolkit-example-') as folder:
        base = Path(folder)
        workspace = base / 'candidate'

        def cli(*args, success=True):
            proc = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)
            if (proc.returncode == 0) != success:
                raise AssertionError(proc.stderr or proc.stdout)
            return json.loads(proc.stdout if success else proc.stderr)

        def record(kind, value, success=True):
            path = base / 'record.json'
            path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
            return cli('record', '--workspace', workspace, '--kind', kind, '--input', path, success=success)

        doc = base / '需求.docx'
        with zipfile.ZipFile(doc, 'w') as z:
            z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>合成案例：活动转化目标18%；本人协调报名字段和验收清单，工程团队负责实现。没有对照实验。</w:t></w:r></w:p></w:body></w:document>')
        sheet = base / '活动.xlsx'
        with zipfile.ZipFile(sheet, 'w') as z:
            z.writestr('xl/workbook.xml', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="实绩" sheetId="1" r:id="r1"/></sheets></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr('xl/worksheets/sheet1.xml', '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><v>15</v></c><c r="B1"><v>17</v></c><c r="C1"><f>B1-A1</f><v>2</v></c></row></sheetData></worksheet>')
        cli('init', '--workspace', workspace, '--goal', 'inventory', '--mode', 'standalone')
        report = cli('ingest', '--workspace', workspace, doc, sheet)
        assert report['complete']
        sources = [m['source_id'] for m in report['materials']]
        assert report['materials'][1]['segments'][2]['formula'] == 'B1-A1'
        checks.append('DOCX/XLSX parsed with source locators, formula and stored cache; no JD required')
        record('project', {'id': 'P1', 'name': '合成活动报名改进'})
        # These are explicit declarations from the synthetic fixture, not automatic inference.
        record('fact', {'id': 'F1', 'project_id': 'P1', 'text': '本人协调字段和验收；工程团队实现', 'status': 'confirmed', 'source_ids': [sources[0]], 'locator': 'word/document.xml#paragraph-1'})
        record('fact', {'id': 'F2', 'project_id': 'P1', 'text': '实绩15%到17%，目标18%不是已实现结果，因果未知', 'status': 'confirmed', 'source_ids': sources, 'evidence_locations': [
            {'source_id': sources[0], 'locator': 'word/document.xml#paragraph-1'},
            *({'source_id': sources[1], 'locator': f'xlsx:实绩!{cell}1'} for cell in 'ABC')],
            'metric': {'baseline': 15, 'result': 17, 'change_type': 'percentage_points', 'displayed_change': 2}})
        record('fact', {'id': 'F3', 'text': '个人带来的净增量未知', 'status': 'unknown', 'source_ids': []})
        record('capability', {'id': 'K1', 'name': '需求协调', 'assessment': 'provisional', 'fact_ids': ['F1']})
        record('artifact', {'id': 'A0', 'kind': 'historical_answer', 'path': 'answers/invalid.md', 'status': 'complete', 'fact_ids': ['F3']}, success=False)
        checks.append('Unknown causal attribution rejected in completed historical answer')
        record('target', {'id': 'T1', 'role': 'PM', 'active': True})
        answer = workspace / 'answers' / 'pm.md'
        answer.parent.mkdir(parents=True)
        answer.write_text('合成教学稿，非模型输出：我协调了报名字段和验收清单，工程团队负责实现。同口径转化从15%到17%，提高2个百分点；18%是目标，没有对照实验，不能确认变化由我的工作造成。\n', encoding='utf-8')
        record('artifact', {'id': 'A1', 'kind': 'spoken_answer', 'target_id': 'T1', 'path': 'answers/pm.md',
                            'status': 'complete', 'fact_ids': ['F1', 'F2'], 'claim_audit': {
                                'coverage_reviewed': True,
                                'document_sha256': hashlib.sha256(answer.read_bytes()).hexdigest(),
                                'claims': [
                                    {'text': '我协调了报名字段和验收清单，工程团队负责实现', 'category': 'role',
                                     'verdict': 'supported', 'fact_ids': ['F1']},
                                    {'text': '同口径转化从15%到17%，提高2个百分点；18%是目标，没有对照实验，不能确认变化由我的工作造成', 'category': 'result',
                                     'verdict': 'supported', 'fact_ids': ['F2']},
                                ]}})
        audit = cli('audit', '--workspace', workspace, '--artifact', 'A1')
        assert audit['document_matches'] and len(audit['claims'][1]['sources']) == 4
        checks.append('Exact historical text version is linked to reviewed claims and cross-file source locations')
        record('target', {'id': 'T2', 'role': 'Operations', 'active': True})
        assert not cli('status', '--workspace', workspace)['stale_artifacts']
        checks.append('Target switching reuses facts while preserving previous scoped artifact')
        record('observation', {'id': 'O1', 'kind': 'practice', 'assistance': 'demonstrated', 'capability_ids': ['K1'], 'excerpt': '合成：看到示范后的复述'})
        record('capability', {'id': 'K1', 'assessment': 'observed', 'observation_ids': ['O1']}, success=False)
        cli('stage', '--workspace', workspace, '--stage', 'practice', '--status', 'waiting_for_user', '--reason', 'Await independent actual response')
        assert cli('status', '--workspace', workspace)['next_action']['needs_user']
        checks.append('Assisted replay not counted as independent competence; actual response remains pending')
        with zipfile.ZipFile(sheet, 'w') as z:
            z.writestr('xl/workbook.xml', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>')
            z.writestr('xl/_rels/workbook.xml.rels', '<Relationships/>')
        cli('ingest', '--workspace', workspace, sheet)
        status = cli('status', '--workspace', workspace)
        assert 'A1' in status['stale_artifacts'] and 'F2' in status['needs_review_facts']
        assert cli('validate', '--workspace', workspace)['valid']
        checks.append('Source correction survives reload, marks dependent fact and answer for review')
        result = {'kind': 'scripted_integration', 'synthetic_only': True, 'model_invoked': False, 'checks': checks, 'counts': status['counts'], 'stale_artifacts': status['stale_artifacts'], 'next_action': status['next_action'], 'limits': 'Checks declared metadata and arithmetic, not semantic truth or actual candidate performance.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.output), ensure_ascii=False, indent=2))
