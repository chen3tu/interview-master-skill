#!/usr/bin/env python3
"""Exercise the installed Toolkit's resume workflow using only synthetic inputs."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(output, skill):
    output.mkdir(parents=True, exist_ok=False)
    workspace = output / 'candidate'
    request = output / 'request.json'
    main_cli = skill / 'tools' / 'interview_toolkit.py'
    word_cli = skill / 'tools' / 'resume_export.py'

    def call(cli_file, *args, data=None):
        if data is not None:
            request.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            args += ('--input', request)
        result = subprocess.run(
            [sys.executable, str(cli_file), *map(str, args)], capture_output=True, text=True, check=False,
        )
        if result.returncode:
            raise ValueError(result.stderr or result.stdout)
        return json.loads(result.stdout)

    def toolkit(command, *args, data=None):
        return call(main_cli, command, '--workspace', workspace, *args, data=data)

    def resume(action, **data):
        return toolkit('resume', data={'action': action, **data})

    toolkit('init', '--goal', 'resume')
    for ident, role in [('T-GROWTH', '海外证券增长产品'), ('T-OPS', '产品运营')]:
        toolkit('record', '--kind', 'target', data={'id': ident, 'role': role, 'active': True})
    toolkit('record', '--kind', 'target', data={'id': 'T-GROWTH', 'active': True})
    confirmed = '负责获批到首入金的漏斗分析，与运营核对关键节点，提交转化卡点与优化建议。'
    toolkit('record', '--kind', 'source', data={
        'id': 'S-ACTION', 'kind': 'user_statement', 'statement': confirmed,
        'sha256': hashlib.sha256(confirmed.encode()).hexdigest(),
    })
    toolkit('record', '--kind', 'fact', data={
        'id': 'F-ACTION', 'text': confirmed, 'status': 'confirmed', 'source_ids': ['S-ACTION'],
    })
    resume('edit', resume_id='R-GROWTH', base=0, target_id='T-GROWTH', edits=[{
        'section_id': 'projects', 'section_title': '项目经历', 'entry_id': 'first-funding',
        'text': '### 证券开户与首入金\n- ' + confirmed, 'fact_ids': ['F-ACTION'],
    }])
    resume('confirm', resume_id='R-GROWTH', base=1, entry_ids=['first-funding'])
    resume('edit', resume_id='R-GROWTH', base=2, edits=[{
        'section_id': 'work', 'section_title': '工作经历', 'entry_id': 'campaign-work',
        'text': '### 增长产品经理 · 2023–2026\n- 组织假设澄清，协同复盘 campaign funnel。', 'fact_ids': [],
    }])
    result = resume('assemble', resume_id='R-GROWTH', base=3, revision_id='V1', title='示例候选人')
    artifact_id = result['revision']['artifact_id']
    markdown = workspace / result['revision']['path']
    assert confirmed in markdown.read_text(encoding='utf-8')
    resume('select', target_id='T-GROWTH', resume_id='R-GROWTH', revision_id='V1')
    word = output / 'example-resume.docx'
    export = call(word_cli, '--input', markdown, '--output', word)
    expected_word = hashlib.sha256(word.read_bytes()).hexdigest()
    external = output / 'external-submitted.docx'
    shutil.copyfile(word, external)
    resume('submit', target_id='T-GROWTH', submission_id='SUB-D1', resume_id='R-GROWTH',
           revision_id='V1', source_file=str(external.resolve()))
    external.write_bytes(b'Edited externally after submitting')
    stored = toolkit('resumes')['submissions']['SUB-D1']
    assert stored['snapshot_sha256'] == expected_word and stored['snapshot_matches']
    assert hashlib.sha256((workspace / stored['snapshot_path']).read_bytes()).hexdigest() == expected_word
    project_snapshot = toolkit('handoff')['resume']
    assert 'V1' in json.dumps(project_snapshot, ensure_ascii=False)

    toolkit('record', '--kind', 'capability', data={
        'id': 'K-EXPERIMENT', 'name': '实验设计', 'assessment': 'provisional', 'fact_ids': ['F-ACTION'],
    })
    toolkit('record', '--kind', 'observation', data={
        'id': 'O-BASE', 'kind': 'mock', 'excerpt': '合成作答：我会先核对分母。',
        'assistance': 'independent', 'capability_ids': ['K-EXPERIMENT'],
    })
    for target, prompt in [('T-GROWTH', '获批后分流，哪个入金护栏会让你暂停？'),
                           ('T-OPS', '渠道异常时，哪项运营流程先回滚？')]:
        linked_resume = {'resume_version_id': artifact_id} if target == 'T-GROWTH' else {}
        toolkit('retest', data={'action': 'queue', 'id': target, 'target_id': target, 'round_id': 'first',
                                'original_observation_id': 'O-BASE', 'capability_id': 'K-EXPERIMENT',
                                **linked_resume,
                                'prompt': prompt, 'changed_constraint': '用新约束独立回答',
                                'criteria': '阈值与决策对应', 'feedback': '补足判断与边界'})
        toolkit('retest', data={'action': 'start', 'id': target})
        toolkit('record', '--kind', 'target', data={'id': target, 'active': True})
        assert toolkit('handoff')['pending_question'] == prompt
    toolkit('record', '--kind', 'target', data={'id': 'T-GROWTH', 'active': True})
    handoff = toolkit('handoff')
    assert handoff['pending_question'] == '获批后分流，哪个入金护栏会让你暂停？'
    assert handoff['pending_retests'][0]['resume_version_id'] == artifact_id
    report = {
        'mode': 'scripted CLI with synthetic documents',
        'checks': ['confirmed segment survives a second edit and compilation',
                   'DOCX export uses the assembled body',
                   'submitted Word hash survives change to the original file',
                   'different targets preserve and recover their own pending questions'],
        'word_export': export,
        'limits': 'This check does not review page images or a real candidate answer.',
    }
    (output / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New directory outside the installed skill')
    parser.add_argument('--skill', type=Path, default=ROOT, help='Extracted package or repository root')
    args = parser.parse_args()
    print(json.dumps(run(args.output.resolve(), args.skill.resolve()), ensure_ascii=False, indent=2))
