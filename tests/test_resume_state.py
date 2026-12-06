import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.toolkit.resumes import apply_resume, resume_summary
from tools.toolkit.state import (
    handoff_summary,
    load_state,
    new_state,
    register_source,
    save_state,
    upsert_record,
)


class ResumeStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name).resolve()
        self.state_path = self.workspace / "toolkit-state.json"
        self.state = new_state(goal="resume", mode="standalone")
        for target, role in (("T", "增长产品"), ("O", "项目运营")):
            upsert_record(self.state, "target", {"id": target, "role": role})
        register_source(self.state, {"id": "S", "kind": "user_statement", "text": "核对了首入金漏斗"})
        upsert_record(self.state, "fact", {
            "id": "F", "text": "核对了首入金漏斗", "source_ids": ["S"], "status": "confirmed",
        })
        save_state(self.state_path, self.state)

    def apply(self, action, resume_id="R", **fields):
        state = load_state(self.state_path)
        return apply_resume(
            state, {"action": action, "resume_id": resume_id, **fields}, self.workspace,
            lambda value: save_state(self.state_path, value),
        )

    def edit(self, base=0, text="### 同名项目\n- 核对了首入金漏斗", target_id="T"):
        return self.apply("edit", base=base, target_id=target_id, edits=[{
            "section_id": "projects", "section_title": "项目经历", "entry_id": "P1",
            "text": text, "fact_ids": ["F"],
        }])

    def test_confirm_edit_another_same_named_entry_and_assemble_exact_text(self):
        self.edit()
        draft = self.apply("confirm", base=1, entry_ids=["P1"])["draft"]
        self.assertEqual(draft["generation"], 2)
        self.apply("edit", base=2, edits=[{
            "section_id": "projects", "entry_id": "P2",
            "text": "### 同名项目\n- 协同查验配置",
        }])
        result = self.apply("assemble", base=3, revision_id="V1")["revision"]
        expected = "# 简历\n\n## 项目经历\n\n### 同名项目\n- 核对了首入金漏斗\n\n### 同名项目\n- 协同查验配置\n"
        self.assertEqual((self.workspace / result["path"]).read_text(), expected)
        self.assertEqual(result["entry_ids"], ["P1", "P2"])
        self.assertEqual(result["unconfirmed_entries"], ["P2"])
        self.assertEqual(result["sha256"], hashlib.sha256(expected.encode()).hexdigest())
        self.assertEqual(self.apply("assemble", base=3, revision_id="V1")["revision"], result)
        self.edit(base=3, text="### 同名项目\n- 重新核对执行边界")
        newer = self.apply("assemble", base=4, revision_id="V2")["revision"]
        self.assertEqual(newer["parent"], "V1")
        self.assertEqual(newer["unconfirmed_entries"], ["P1", "P2"])
        self.assertEqual((self.workspace / result["path"]).read_text(), expected)

    def test_submission_snapshot_survives_source_and_working_file_changes(self):
        self.edit()
        revision = self.apply("assemble", base=1, revision_id="V1")["revision"]
        draft_path = self.workspace / revision["path"]
        original = draft_path.read_bytes()
        export = self.workspace / "实际投递.md"
        export.write_bytes(original)
        args = {"target_id": "T", "submission_id": "A", "revision_id": "V1",
                "source_file": str(export)}
        first = self.apply("submit", **args)["submission"]
        self.assertEqual(self.apply("submit", **args)["submission"], first)
        state = load_state(self.state_path)
        register_source(state, {"id": "S", "kind": "user_statement", "text": "更新后的数据范围"})
        upsert_record(state, "target", {"id": "T", "active": True})
        save_state(self.state_path, state)
        draft_path.write_text("被编辑过的原稿")
        export.write_text("被编辑过的导出")
        result = handoff_summary(load_state(self.state_path), self.workspace)["resume"]
        self.assertEqual(result["reason"], "submitted")
        self.assertEqual(result["revision"]["status"], "stale")
        self.assertTrue(result["revision"]["document_matches"])
        self.assertEqual((self.workspace / result["revision"]["path"]).read_bytes(), original)
        snapshot = self.workspace / first["snapshot_path"]
        self.assertEqual(snapshot.read_bytes(), original)
        self.assertTrue(result["submission"]["snapshot_matches"])
        snapshot.write_text("投递快照被修改")
        self.assertFalse(resume_summary(load_state(self.state_path), self.workspace, "T")["submission"]["snapshot_matches"])
        snapshot.unlink()
        self.assertFalse(resume_summary(load_state(self.state_path), self.workspace, "T")["submission"]["snapshot_matches"])
        with self.assertRaisesRegex(ValueError, "differs"):
            self.apply("submit", **args)
        self.assertEqual(resume_summary(load_state(self.state_path), self.workspace, "O")["reason"], "unavailable")

    def test_multiple_submissions_need_selection_and_wrong_target_is_rejected(self):
        self.edit()
        self.apply("assemble", base=1, revision_id="V1")
        a = self.apply("submit", target_id="T", submission_id="A", revision_id="V1")
        self.assertEqual(a["submission"]["snapshot_status"], "unavailable")
        self.edit(base=1, text="- 协同复核合规条件")
        self.apply("assemble", base=2, revision_id="V2")
        self.apply("submit", target_id="T", submission_id="B", revision_id="V2")
        state = load_state(self.state_path)
        self.assertEqual(resume_summary(state, self.workspace, "T")["reason"], "multiple_submissions")
        with self.assertRaisesRegex(ValueError, "different target"):
            self.apply("select", target_id="O", revision_id="V2")
        self.apply("select", target_id="T", submission_id="A", revision_id="V1")
        selected = resume_summary(load_state(self.state_path), self.workspace, "T")
        self.assertEqual(selected["submission"]["id"], "A")
        self.assertEqual(selected["revision"]["id"], "V1")

    def test_failed_state_save_removes_unregistered_version_and_allows_retry(self):
        self.edit()
        state = load_state(self.state_path)
        prev = self.state_path.read_bytes()
        request = {"action": "assemble", "base": 1, "resume_id": "R", "revision_id": "V1"}

        def fail_save(_):
            raise OSError("injected write error")

        with self.assertRaisesRegex(OSError, "injected"):
            apply_resume(state, request, self.workspace, fail_save)
        self.assertEqual(self.state_path.read_bytes(), prev)
        self.assertFalse((self.workspace / "resumes/R/V1.md").exists())
        self.apply("assemble", base=1, revision_id="V1")

    def test_legacy_reads_preserve_bytes_and_concurrent_edits_serialize(self):
        state = new_state()
        del state["workflow"]["stages"]["resume"]
        state["workflow"]["stages"]["practice"] = {
            "status": "waiting_for_user", "reason": "", "pending_question": "原题",
        }
        state["workflow"]["current_stage"] = "practice"
        save_state(self.state_path, state)
        previous = self.state_path.read_bytes()
        cli = Path(__file__).resolve().parents[1] / "tools/interview_toolkit.py"
        args = [sys.executable, str(cli)]
        for command in ("resumes", "handoff"):
            result = subprocess.run(
                [*args, command, "--workspace", str(self.workspace)], capture_output=True, text=True,
                check=True,
            )
            if command == "handoff":
                self.assertEqual(json.loads(result.stdout)["pending_question"], "原题")
        self.assertEqual(self.state_path.read_bytes(), previous)
        self.assertFalse((self.workspace / ".toolkit-state.lock").exists())

        def edit_in_process(text):
            request_file = self.workspace / f"request-{text}.json"
            request_file.write_text(json.dumps({
                "action": "edit", "resume_id": "R", "base": 0, "edits": [
                    {"section_id": "P", "section_title": "项目", "entry_id": "A", "text": text},
                ],
            }), encoding="utf-8")
            return subprocess.run([
                *args, "resume", "--workspace", str(self.workspace), "--input", str(request_file),
            ], capture_output=True, text=True)

        with ThreadPoolExecutor() as pool:
            results = list(pool.map(edit_in_process, ("甲", "乙")))
        self.assertEqual(sorted(result.returncode for result in results), [0, 2])
        self.assertIn("Stale resume draft", next(result.stderr for result in results if result.returncode))
        persisted = load_state(self.state_path)
        self.assertEqual(persisted["resume_workspace"]["drafts"]["R"]["generation"], 1)
        self.assertEqual(handoff_summary(persisted)["pending_question"], "原题")


if __name__ == "__main__":
    unittest.main()
