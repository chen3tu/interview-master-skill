import hashlib
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from pathlib import Path

from tools.toolkit.materials import extract_material


class MaterialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def archive(self, name, members):
        path = self.root / name
        with zipfile.ZipFile(path, 'w') as z:
            for member, content in members.items():
                z.writestr(member, content)
        return path

    def test_docx_paragraph_and_table_have_stable_locations(self):
        path = self.archive('需求.docx', {'word/document.xml': '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>目标18%</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>本人负责需求</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'})
        before = path.read_bytes()
        out = extract_material(path)
        self.assertEqual(out['status'], 'read')
        self.assertEqual([s['text'] for s in out['segments']], ['目标18%', '本人负责需求'])
        self.assertNotEqual(out['segments'][0]['locator'], out['segments'][1]['locator'])
        self.assertIn('table', out['segments'][1]['locator'])
        self.assertEqual(out, extract_material(path))
        self.assertEqual(out['sha256'], hashlib.sha256(before).hexdigest())
        self.assertEqual(path.read_bytes(), before)

    def test_xlsx_keeps_formula_cache_sheet_metadata_and_merges(self):
        path = self.archive('活动.xlsx', {
            'xl/workbook.xml': '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="效果" sheetId="1" state="hidden" r:id="r1"/></sheets></workbook>',
            'xl/_rels/workbook.xml.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="worksheets/sheet1.xml" Type="worksheet"/></Relationships>',
            'xl/sharedStrings.xml': '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>转化率</t></si></sst>',
            'xl/worksheets/sheet1.xml': '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>15</v></c><c r="C1"><f>B1+2</f><v>17</v></c><c r="D1"><f>C1+1</f></c></row></sheetData><mergeCells><mergeCell ref="A2:B2"/></mergeCells></worksheet>'})
        out = extract_material(path)
        self.assertEqual(out['status'], 'read')
        cells = {s['locator'].split('!')[-1]: s for s in out['segments']}
        self.assertEqual(cells['A1']['text'], '转化率')
        self.assertEqual(cells['C1']['formula'], 'B1+2')
        self.assertEqual(cells['C1']['cached_value'], '17')
        self.assertIsNone(cells['D1']['cached_value'])
        self.assertTrue(out['warnings'])
        self.assertIn('A2:B2', str(out['metadata']))
        self.assertIn('hidden', str(out['metadata']))

    def test_csv_and_plain_text_preserve_source_positions(self):
        p = self.root / '效果.csv'
        p.write_text('\ufeffmetric,value\nconversion,17\n', encoding='utf-8')
        out = extract_material(p)
        self.assertEqual(out['status'], 'read')
        self.assertTrue(any(s['text'] == '17' for s in out['segments']))
        p = self.root / 'notes.md'
        p.write_text('第一行\n第二行\n', encoding='utf-8')
        self.assertEqual(len(extract_material(p)['segments']), 2)

    def test_unsupported_missing_and_corrupt_files_are_explicit(self):
        p = self.root / 'legacy.xls'
        p.write_bytes(b'old binary')
        self.assertEqual(extract_material(p)['status'], 'unsupported')
        self.assertEqual(extract_material(self.root / 'missing.docx')['status'], 'error')
        p = self.root / 'broken.docx'
        p.write_bytes(b'not zip')
        self.assertEqual(extract_material(p)['status'], 'error')

    def test_xml_entities_and_external_relationships_are_not_followed(self):
        p = self.archive('bad.docx', {'word/document.xml': '<!DOCTYPE x [<!ENTITY a "secret">]><x>&a;</x>'})
        self.assertEqual(extract_material(p)['status'], 'error')
        p = self.archive('external.xlsx', {
            'xl/workbook.xml': '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="外部" sheetId="1" r:id="r1"/></sheets></workbook>',
            'xl/_rels/workbook.xml.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="https://example.invalid/private" TargetMode="External"/></Relationships>'})
        out = extract_material(p)
        self.assertTrue(out['warnings'])
        self.assertEqual(out['segments'], [])

    def test_utf16_xml_entities_and_oversized_parts_are_rejected(self):
        xml = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE w:document [<!ENTITY x "invented">]><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>&x;</w:t></w:r></w:p></w:body></w:document>'
        p = self.archive('utf16.docx', {'word/document.xml': xml.encode('utf-16')})
        self.assertEqual(extract_material(p)['status'], 'error')
        p = self.archive('large.docx', {'word/document.xml': '<document/>'})
        with patch('tools.toolkit.materials.MAX_XML_BYTES', 4):
            self.assertEqual(extract_material(p)['status'], 'error')

    def test_malformed_csv_is_reported_and_truncation_is_explicit(self):
        p = self.root / 'broken.csv'
        p.write_text('"unclosed')
        self.assertEqual(extract_material(p)['status'], 'error')
        p.write_text('one,two,three')
        with patch('tools.toolkit.materials.MAX_SEGMENTS', 2):
            result = extract_material(p)
        self.assertTrue(result['metadata']['truncated'])
        self.assertEqual(len(result['segments']), 2)

    def test_omitted_word_containers_and_empty_documents_warn(self):
        p = self.archive('controls.docx', {'word/document.xml': '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:sdt><w:sdtContent><w:p><w:r><w:t>not covered</w:t></w:r></w:p></w:sdtContent></w:sdt></w:body></w:document>'})
        result = extract_material(p)
        self.assertTrue(result['warnings'])
        self.assertEqual(result['segments'], [])


if __name__ == '__main__':
    unittest.main()
