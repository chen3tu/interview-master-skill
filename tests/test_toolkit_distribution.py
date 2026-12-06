import hashlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.build_release import MODULES, build_release
from scripts.validate_repository import validate_runtime

ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_every_standalone_archive_has_closed_references_and_runnable_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for module in MODULES:
                with self.subTest(module=module):
                    archive = build_release(ROOT, '5.0.0-alpha.1', base / 'dist', module=module)
                    output = base / module
                    with zipfile.ZipFile(archive) as z:
                        z.extractall(output)
                        self.assertEqual(sum(p.endswith('/SKILL.md') for p in z.namelist()), 1)
                    payload = output / ('interview-' + module)
                    self.assertEqual(validate_runtime(payload), [])
                    result = subprocess.run([sys.executable, str(payload / 'tools/interview_toolkit.py'), '--help'], text=True, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    if module == 'resume':
                        payload_entry = (payload / 'SKILL.md').read_text(encoding='utf-8')
                        self.assertIn('name: interview-resume', payload_entry)
                        self.assertTrue((payload / 'references/resume_workflow.md').is_file())
                        exporter = subprocess.run(
                            [sys.executable, str(payload / 'tools/resume_export.py'), '--help'],
                            text=True, capture_output=True,
                        )
                        self.assertEqual(exporter.returncode, 0, exporter.stderr)

    def test_full_toolkit_archive_is_deterministic_and_excludes_workspaces(self):
        with tempfile.TemporaryDirectory() as temp:
            first = build_release(ROOT, '5.0.0-alpha.1', Path(temp) / 'a')
            second = build_release(ROOT, '5.0.0-alpha.1', Path(temp) / 'b')
            self.assertEqual(hashlib.sha256(first.read_bytes()).hexdigest(), hashlib.sha256(second.read_bytes()).hexdigest())
            with zipfile.ZipFile(first) as z:
                self.assertEqual(sum(p.endswith('/SKILL.md') for p in z.namelist()), 8)
                self.assertIn('interview-master/skills/interview-resume/SKILL.md', z.namelist())
                self.assertFalse(any('/tests/' in p or '/evals/' in p or '/tasks/' in p or '__pycache__' in p for p in z.namelist()))


if __name__ == '__main__':
    unittest.main()
