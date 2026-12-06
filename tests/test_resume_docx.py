import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from tools.toolkit.resume_docx import W, UnsupportedTemplate, export_resume, verify_docx


ROOT = Path(__file__).resolve().parents[1]
BODY = """# 林晓
中英混排 · Growth Product
## 工作经历
### 产品经理 · 样例团队
- 负责**漏斗分析**，追踪实际值 17%。
- [项目说明](https://example.com/project?x=2&y=3)
## 项目
1. 验证单元格与日期。
2. 保留 *实际结果*。
"""


class ResumeDocxTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.source = self.directory / 'resume.md'
        self.source.write_text(BODY, encoding='utf-8')

    def test_native_docx_and_reproducible_readback(self):
        first, second = (self.directory / name for name in ('first.docx', 'second.docx'))
        result = export_resume(self.source, first)
        export_resume(self.source, second)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(verify_docx(first, BODY), result['structure'])
        self.assertEqual(result['structure']['links'], 1)
        self.assertEqual(result['visual_review'], 'not_run')
        with zipfile.ZipFile(first) as archive:
            document = ET.fromstring(archive.read('word/document.xml'))
            styles = ET.fromstring(archive.read('word/styles.xml'))
            self.assertEqual(len(list(document.iter(W + 'numPr'))), 4)
            self.assertEqual(len(list(document.iter(W + 'hyperlink'))), 1)
            self.assertTrue(any(style.get(W + 'styleId') == 'Heading1' for style in styles))
            self.assertIn(b'example.com/project?x=2&amp;y=3', archive.read('word/_rels/document.xml.rels'))

    def test_template_styles_and_settings_are_reused_without_sample_content(self):
        original = self.directory / 'template.md'
        original.write_text('# Template Personal Name\n## Example\nHidden Example', encoding='utf-8')
        template = self.directory / 'template.docx'
        export_resume(original, template, style={'paper': 'Letter', 'body_pt': 12,
                                                  'margins_in': {'left': 0.7}, 'accent': '123ABC'})
        template_bytes = template.read_bytes()
        output = self.directory / 'tailored.docx'
        result = export_resume(self.source, output, template=template, style={'title_pt': 22})
        self.assertTrue(result['template_applied'])
        self.assertEqual(template.read_bytes(), template_bytes)
        with zipfile.ZipFile(output) as archive:
            document = archive.read('word/document.xml')
            styles = archive.read('word/styles.xml')
            self.assertIn(b'w:w="12240"', document)
            self.assertIn(b'w:left="1008"', document)
            self.assertIn(b'w:val="123ABC"', styles)
            self.assertIn(b'w:val="44"', styles)
            self.assertIn(b'w:val="24"', styles)
            self.assertNotIn(b'Template Personal Name', document)

    def _rewrite(self, path, member, changes, additions=()):
        buffer = io.BytesIO()
        with zipfile.ZipFile(path) as original, zipfile.ZipFile(buffer, 'w') as updated:
            for name in original.namelist():
                value = original.read(name)
                updated.writestr(name, changes(value) if name == member else value)
            for name, value in additions:
                updated.writestr(name, value)
        path.write_bytes(buffer.getvalue())

    def test_unsupported_layout_fallback_and_originals_intact(self):
        template = self.directory / 'template.docx'
        export_resume(self.source, template)
        self._rewrite(template, 'word/document.xml', lambda value: value.replace(b'w:num="1"', b'w:num="2"'))
        original = template.read_bytes()
        output = self.directory / 'fallback.docx'
        with self.assertRaisesRegex(UnsupportedTemplate, 'single-column'):
            export_resume(self.source, output, template=template)
        self.assertFalse(output.exists())
        result = export_resume(self.source, output, template=template, fallback=True)
        self.assertFalse(result['template_applied'])
        self.assertIn('standard layout', result['warnings'][0])
        self.assertEqual(template.read_bytes(), original)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            export_resume(self.source, output)

    def test_no_comments_carry_forward_and_order_is_explicit(self):
        template = self.directory / 'template.docx'
        export_resume(self.source, template)
        self._rewrite(template, 'word/styles.xml', lambda text: text,
                      [('word/comments.xml', b'<comments>Never include this</comments>')])
        output = self.directory / 'sorted.docx'
        result = export_resume(self.source, output, template=template, style={'section_order': ['项目', '工作经历']})
        with zipfile.ZipFile(output) as archive:
            self.assertNotIn('word/comments.xml', archive.namelist())
        with self.assertRaisesRegex(ValueError, 'paragraph order'):
            verify_docx(output, BODY)
        self.assertTrue(verify_docx(output, BODY, section_order=result['section_order'])['matches'])

    def test_confirmed_body_mismatch_even_if_only_link_target_changed(self):
        output = self.directory / 'resume.docx'
        export_resume(self.source, output)
        self._rewrite(output, 'word/_rels/document.xml.rels', lambda text: text.replace(b'example.com', b'different.test'))
        with self.assertRaisesRegex(ValueError, 'hyperlink targets'):
            verify_docx(output, BODY)

    def test_editable_tables_and_numbering_preserve_structure(self):
        body = "# 林晓\n2024. 年度工作\n## 技能\n| 能力 | 证据 |\n| --- | --- |\n| 实验设计 | [案例](https://example.com/example) |\n7. 验证数据\n8. 解读结果\n"
        self.source.write_text(body, encoding='utf-8')
        output = self.directory / 'competence.docx'
        export_resume(self.source, output)
        self.assertTrue(verify_docx(output, body)['matches'])
        with zipfile.ZipFile(output) as archive:
            document = ET.fromstring(archive.read('word/document.xml'))
            numbering = ET.fromstring(archive.read('word/numbering.xml'))
            self.assertEqual(len(list(document.iter(W + 'tc'))), 4)
            self.assertEqual(len(list(document.iter(W + 'numPr'))), 2)
            self.assertEqual([item.get(W + 'val') for item in numbering.iter(W + 'startOverride')], ['7'])

    def test_cli_errors_keep_source_and_do_not_leave_a_file(self):
        layout = self.directory / 'invalid.json'
        layout.write_text(json.dumps({'margins_in': {'left': .1}}))
        output = self.directory / 'bad.docx'
        result = subprocess.run([sys.executable, str(ROOT / 'tools/resume_export.py'), '--input',
                                 str(self.source), '--output', str(output), '--style', str(layout)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('margins', json.loads(result.stderr)['error'])
        self.assertFalse(output.exists())
        self.assertEqual(self.source.read_text(encoding='utf-8'), BODY)


if __name__ == '__main__':
    unittest.main()
