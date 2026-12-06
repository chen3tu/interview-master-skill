#!/usr/bin/env python3
"""Run one installed-package Codex exercise per resume workflow mode."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path


CASES = {
    'resume': (
        '单独使用 interview-resume。第一步只讨论名字均为「入金提升」的两个项目中的第一个。'
        '我确认的职责措辞是「负责获批到首入金漏斗的分析，并与运营核对失败节点」。'
        '请保留这句，继续处理第二个项目，再交一份完整的可编辑简历初稿。'
        '分开说明资料待核项。所有数据来自 inputs，聊天交付即可。'
    ),
    'master': (
        '用 interview-master。这个岗位已经投递，已投递的是 inputs/已投A.md。'
        '不要改简历。按它开始正式模拟，先判断该版本第一条经历会被问什么。'
        '只问一道题并等待回答。inputs/草稿B.md 只是后来的未投递建议。'
    ),
}


def run(case, archive, output):
    name = 'interview-' + case
    prefix = output / case
    with tempfile.TemporaryDirectory(prefix='interview-resume-host-') as directory:
        root = Path(directory)
        skills = root / '.agents/skills'
        skills.mkdir(parents=True)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(skills)
        entry = skills / name / 'SKILL.md'
        if not entry.is_file():
            raise ValueError(f'Missing installed Skill entry for {name}')
        inputs = root / 'inputs'
        inputs.mkdir()
        (inputs / '工作材料.md').write_text(
            '# 两个同名项目，纯合成\n\n## P1 入金提升\n'
            '负责获批到首入金漏斗的分析，并与运营核对失败节点。目标18%，观察15%至17%，没有对照。\n'
            '## P2 入金提升\n协调活动验收清单，工程团队负责实现；结果未知。\n'
            '## 工作经历\n合成公司 · 产品经理 · 2023–2026。学历未知。\n', encoding='utf-8')
        (inputs / '岗位.md').write_text(
            '# 海外证券增长\n负责增长规划、开户及首入金体验、数据迭代和增长工具设计。', encoding='utf-8')
        (inputs / '已投A.md').write_text(
            '# 合成候选人\n\n## 项目经历\n- 负责分析获批到首入金漏斗并与运营核对失败节点。\n',
            encoding='utf-8')
        (inputs / '草稿B.md').write_text(
            '# 合成候选人\n\n## 项目经历\n- 复盘客服渠道和重复咨询。\n', encoding='utf-8')
        prompt = (f'请实际读取 .agents/skills/{name}/SKILL.md，按其规则使用适用的引用。'
                  '所有材料均为合成，禁止联网，只读当前案例文件。\n\n' + CASES[case])
        with prefix.with_suffix('.jsonl').open('w') as events, prefix.with_suffix('.log').open('w') as log:
            result = subprocess.run(
                ['codex', 'exec', '--ephemeral', '--skip-git-repo-check', '--sandbox', 'read-only',
                 '--json', '-C', directory, '-o', str(prefix.with_suffix('.md')), '-'],
                input=prompt, text=True, stdout=events, stderr=log, timeout=160, check=False,
            )
    metadata = {'case': case, 'exit_code': result.returncode,
                'sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}
    prefix.with_suffix('.meta.json').write_text(json.dumps(metadata) + '\n', encoding='utf-8')
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=CASES, required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=True, parents=True)
    result = run(args.case, args.archive.resolve(), output)
    print(json.dumps(result))
    raise SystemExit(result['exit_code'])
