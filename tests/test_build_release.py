import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.build_release import build_release


class BuildReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "repository"
        (self.root / "references" / "nested").mkdir(parents=True)
        (self.root / "SKILL.md").write_text(
            "# Skill\n\n[Guide](references/guide.md)\n", encoding="utf-8"
        )
        (self.root / "references" / "guide.md").write_text(
            "# Guide\n", encoding="utf-8"
        )
        (self.root / "references" / "nested" / "example.txt").write_text(
            "example\n", encoding="utf-8"
        )
        (self.root / "README.md").write_text("# Repository\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_archive_contains_only_skill_payload(self) -> None:
        archive = build_release(self.root, "3.0.0", self.root / "dist")

        with zipfile.ZipFile(archive) as bundle:
            names = bundle.namelist()

        self.assertEqual(
            names,
            [
                "interview-master/SKILL.md",
                "interview-master/references/guide.md",
                "interview-master/references/nested/example.txt",
            ],
        )
        self.assertNotIn("interview-master/README.md", names)

    def test_repeated_builds_have_identical_hashes(self) -> None:
        first = build_release(self.root, "3.0.0", self.root / "first")
        second = build_release(self.root, "3.0.0", self.root / "second")

        first_hash = hashlib.sha256(first.read_bytes()).hexdigest()
        second_hash = hashlib.sha256(second.read_bytes()).hexdigest()

        self.assertEqual(first_hash, second_hash)

    def test_development_and_candidate_files_are_not_packaged(self) -> None:
        for folder in ("evals", "tasks", "interview-workspace"):
            (self.root / folder).mkdir()
            (self.root / folder / "private.md").write_text("synthetic private marker")
        archive = build_release(self.root, "4.0.0-rc.1", self.root / "dist")
        with zipfile.ZipFile(archive) as bundle:
            self.assertFalse(any("private.md" in name for name in bundle.namelist()))

    def test_runtime_dependency_on_repository_document_is_rejected(self) -> None:
        guide = self.root / "references" / "guide.md"
        guide.write_text("[Dependency](../README.md)\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outside release payload"):
            build_release(self.root, "4.0.0-rc.1", self.root / "dist")

    def test_symlinked_payload_file_is_rejected(self) -> None:
        external_path = Path(self.temp_dir.name) / "private.txt"
        external_path.write_text("must not be packaged\n", encoding="utf-8")
        (self.root / "references" / "external.md").symlink_to(external_path)

        with self.assertRaisesRegex(
            ValueError,
            "Symlinks are not allowed in release payload",
        ):
            build_release(self.root, "3.0.0", self.root / "dist")

    def add_toolkit(self):
        module = self.root / 'skills' / 'interview-experience'
        module.mkdir(parents=True)
        (module / 'SKILL.md').write_text('---\nname: interview-experience\ndescription: Inventory materials\n---\n\n[Guide](../../references/guide.md)\n')
        with (self.root / 'SKILL.md').open('a') as handle:
            handle.write('\n[Experience](skills/interview-experience/SKILL.md)\n')
        tools = self.root / 'tools' / 'toolkit'
        tools.mkdir(parents=True)
        (tools.parent / 'interview_toolkit.py').write_text('print("toolkit")\n')
        (tools / '__init__.py').write_text('')
        (tools / 'materials.py').write_text('"""Material reader."""\n')
        (tools / 'private.json').write_text('private')
        with (self.root / 'references' / 'guide.md').open('a') as handle:
            handle.write('[Tool](../tools/interview_toolkit.py)\n')

    def test_full_toolkit_bundles_entries_and_only_python_helpers(self):
        self.add_toolkit()
        archive = build_release(self.root, '5.0.0-alpha.1', self.root / 'dist')
        with zipfile.ZipFile(archive) as bundle:
            self.assertIn('interview-master/skills/interview-experience/SKILL.md', bundle.namelist())
            self.assertIn('interview-master/tools/toolkit/materials.py', bundle.namelist())
            self.assertFalse(any('private.json' in p for p in bundle.namelist()))

    def test_standalone_module_rewrites_entry_and_closes_references(self):
        self.add_toolkit()
        archive = build_release(self.root, '5.0.0-alpha.1', self.root / 'dist', module='experience')
        with zipfile.ZipFile(archive) as bundle:
            entry = bundle.read('interview-experience/SKILL.md').decode()
            self.assertIn('(references/guide.md)', entry)
            self.assertNotIn('../../references', entry)
            self.assertIn('interview-experience/tools/toolkit/materials.py', bundle.namelist())
            self.assertEqual(sum(p.endswith('/SKILL.md') for p in bundle.namelist()), 1)
            self.assertNotIn('interview-experience/references/nested/example.txt', bundle.namelist())

    def test_module_missing_and_version_path_traversal_are_rejected(self):
        with self.assertRaises(ValueError):
            build_release(self.root, '5.0.0', self.root / 'dist', module='missing')
        with self.assertRaises(ValueError):
            build_release(self.root, '../../outside', self.root / 'dist')


if __name__ == "__main__":
    unittest.main()
