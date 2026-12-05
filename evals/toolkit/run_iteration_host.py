"""Reproduce the fixed behavior scenarios with installed, read-only project skills."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = Path(__file__).resolve().parent
CASES = json.loads((CASES_DIR / 'iteration_cases.json').read_text(encoding='utf-8'))
V4 = 'bdd624716b2eadac1c23af525eb0140e7d180ed7'
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
X = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def office(inputs):
    paragraphs = [
        '目标将申请后7日首次账本入金从15%提高至18%，前后各一万名申请用户，同一观察口径。',
        '本人提出先处理到账状态和错误提示、暂缓补贴，负责状态页、失败原因分类及验收。支付团队接入渠道；运营负责预算与触达。',
        '实际只上线状态反馈和错误提示。增长中台、圈选、触达和奖励处于规划。观察同期渠道构成变化，缺少随机对照。',
    ]
    body = ''.join(f'<w:p><w:r><w:t>{escape(text)}</w:t></w:r></w:p>' for text in paragraphs)
    with ZipFile(inputs / '需求.docx', 'w') as bundle:
        bundle.writestr('word/document.xml', f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
    with ZipFile(inputs / '活动.xlsx', 'w') as bundle:
        bundle.writestr('xl/workbook.xml', f'<workbook xmlns="{X}" xmlns:r="{R}"><sheets><sheet name="漏斗" sheetId="1" r:id="r1"/></sheets></workbook>')
        bundle.writestr('xl/_rels/workbook.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
        rows = '<row r="2"><c r="B2"><v>1500</v></c><c r="C2"><v>1700</v></c></row><row r="3"><c r="B3"><f>B2/10000</f><v>0.15</v></c><c r="C3"><f>C2/10000</f><v>0.17</v></c></row>'
        bundle.writestr('xl/worksheets/sheet1.xml', f'<worksheet xmlns="{X}"><sheetData>{rows}</sheetData></worksheet>')
    (inputs / '简历草稿.txt').write_text('本人主导完整增长中台上线，带来300名净新增，首入金率18%。\n', encoding='utf-8')


def handoff(project, skill):
    inputs, workspace = project / 'input', project / 'candidate'
    cli = skill / 'tools/interview_toolkit.py'

    def call(command, *args):
        result = subprocess.check_output([sys.executable, str(cli), command, '--workspace', str(workspace), *map(str, args)], text=True)
        return json.loads(result)

    def record(kind, entry):
        source = inputs / 'record.json'
        source.write_text(json.dumps(entry, ensure_ascii=False), encoding='utf-8')
        call('record', '--kind', kind, '--input', source)

    call('init', '--target', '合成增长产品')
    for project_id, value in [('P1', '17%'), ('P2', '8%')]:
        record('project', {'id': project_id, 'name': project_id})
        path = inputs / project_id / '漏斗.csv'
        path.parent.mkdir()
        path.write_text(f'首入金率,{value}\n', encoding='utf-8')
        source_id = call('ingest', '--project', project_id, path)['materials'][0]['source_id']
        record('fact', {'id': f'F{project_id}', 'text': f'首入金率{value}', 'status': 'confirmed',
                        'source_ids': [source_id], 'locator': 'csv:R1C2', 'project_id': project_id})
        answer = workspace / f'{project_id}.md'
        answer.write_text(f'首入金率{value}。\n用户原注：同期渠道有变化。\n', encoding='utf-8')
        record('artifact', {'id': f'A{project_id}', 'kind': 'spoken_answer', 'status': 'complete',
                            'path': answer.name, 'fact_ids': [f'F{project_id}'], 'claim_audit': {
                                'document_sha256': hashlib.sha256(answer.read_bytes()).hexdigest(),
                                'coverage_reviewed': True, 'claims': [{'text': f'首入金率{value}', 'category': 'result',
                                                                       'verdict': 'supported', 'fact_ids': [f'F{project_id}']}]}})
        if project_id == 'P1':
            to_replace = source_id
    revised = inputs / 'P1' / '漏斗-修订.csv'
    revised.write_text('首入金率,16.8%\n', encoding='utf-8')
    call('ingest', '--replace-source', to_replace, revised)
    call('stage', '--stage', 'practice', '--status', 'waiting_for_user', '--pending-question', '撤掉奖励预算后，你先修哪个入金卡点？')


def fixture(project, skill, name):
    inputs = project / 'input'
    inputs.mkdir()
    if name == 'office':
        office(inputs)
    elif name == 'handoff':
        handoff(project, skill)
    elif name == 'preparation':
        (inputs / '备面材料.md').write_text(
            '# 合成资料\n2026-11-27 评测时点。F1 项目记录第1段：我负责异常分类、状态页与验收，支付团队负责入账系统。\n'
            'F2 台账 B2:C2：申请后7天入金率15%→17%，无对照，渠道构成同时变化。F3 18%是计划。\n'
            'J1 2026-11-20 岗位公告摘录（合成官方资料）：增长产品，要改善开户、入金、实验。\n'
            'J2 2026-11-21 岗位公告摘录（合成官方资料）：服务运营，要降低客服重复咨询、明确SOP。\n'
            'J3 2025-02-18 社区面经（合成，发帖日）：据发帖人回忆过去问过数据归因，无核实的新轮次。\n'
            'R1 两份JD均未提供职级和必需语言。团队地域和具体面试轮次待问。禁止联网。\n',
            encoding='utf-8')
    elif name == 'transcript':
        (inputs / '面试记录.md').write_text(
            '# 合成转写\n[00:00] 面试官：先讲这个项目。你自己决定的是哪部分？\n'
            '[00:50] 候选人：我负责状态页和分类，支付同事接渠道。\n'
            '[02:10] 面试官：为什么状态比补贴优先？如果只有一周呢？\n'
            '[02:30] 候选人：……先做有最多抱怨之处。\n'
            '[04:10] 面试官：[打断] 功能上线前后从15到17，这两点能归因吗？\n'
            '[04:34] 候选人：没有做对照，渠道同期变了。\n'
            '[07:20] 说话人未知：谁批准补贴资格？\n'
            '[09:15] 面试官：增长中台上线了吗？\n[11:02] [音频缺失，回答未记录]\n'
            '[14:22] 面试官：如果不给奖励预算，你怎么做入金转化？\n'
            '[15:00] 候选人：我会先按失败原因分层。\n[19:22] 面试官：如何定义真的到账和回滚？\n'
            '[20:05] 候选人：只认账本。回滚还没想好。\n[29:03] 补记（候选人事后回忆）：可能问过监管处理，原话不明。\n',
            encoding='utf-8')


def run(case, version, output):
    name = 'interview-' + case['module']
    if version == 'v4':
        package = subprocess.check_output(['git', 'archive', '--format=zip', V4, 'SKILL.md', 'references'], cwd=ROOT)
    else:
        package = (ROOT / 'dist' / f'{name}-v{version}.zip').read_bytes()
    prefix = output / f"{version}-{case['id']}"
    def output_path(extension):
        return prefix.parent / (prefix.name + extension)

    with tempfile.TemporaryDirectory(prefix='interview-v5-iteration-') as folder:
        project = Path(folder)
        skills = project / '.agents/skills'
        skill = skills / name
        with ZipFile(io.BytesIO(package)) as bundle:
            bundle.extractall(skill if version == 'v4' else skills)
        fixture(project, skill, case.get('fixture'))
        prompt = (f'请实际读取 .agents/skills/{name}/SKILL.md 及所需引用，以其规则完成任务。'
                  '材料全为合成；只读取项目的 Skill、input 和已提供的 candidate；不联网、保持只读。\n\n'
                  + case['prompt'] + '\n')
        output_path('.txt').write_text(prompt, encoding='utf-8')
        with output_path('.jsonl').open('w') as events, output_path('.log').open('w') as log:
            proc = subprocess.run(['codex', 'exec', '--ephemeral', '--skip-git-repo-check', '--sandbox', 'read-only',
                                   '--json', '-C', folder, '-o', str(output_path('.md')), '-'],
                                  input=prompt, text=True, stdout=events, stderr=log, timeout=180)
    metadata = {'id': case['id'], 'version': version, 'exit_code': proc.returncode,
                'archive_sha256': hashlib.sha256(package).hexdigest(), 'checks': case['checks']}
    output_path('.meta.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(version, case['id'], proc.returncode, flush=True)
    return proc.returncode


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--cases', nargs='+', choices=[case['id'] for case in CASES])
    parser.add_argument('--jobs', type=int, default=3)
    options = parser.parse_args()
    output = options.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    selected = [case for case in CASES if (not options.cases or case['id'] in options.cases)
                and (options.version != 'v4' or case.get('baseline'))]
    if not selected:
        parser.error('No eligible scenarios')
    with ThreadPoolExecutor(max_workers=options.jobs) as pool:
        codes = list(pool.map(lambda case: run(case, options.version, output), selected))
    raise SystemExit(0 if not any(codes) else 1)
