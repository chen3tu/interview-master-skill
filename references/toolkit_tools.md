# Optional local tools
The [CLI](../tools/interview_toolkit.py) uses Python 3.10+ standard library only. Its [material reader](../tools/toolkit/materials.py), [state engine](../tools/toolkit/state.py) and [metric checker](../tools/toolkit/metrics.py) are optional. Use the host's tools when Python is unavailable; chat-only output includes a complete continuation summary.

Run from an installed Skill using its actual absolute path. Candidate workspace must be outside that folder.
```sh
python3 /path/to/skill/tools/interview_toolkit.py init --workspace /path/to/candidate --goal inventory --mode standalone
python3 /path/to/skill/tools/interview_toolkit.py ingest --workspace /path/to/candidate /path/to/requirements.docx /path/to/activity.xlsx
python3 /path/to/skill/tools/interview_toolkit.py status --workspace /path/to/candidate
python3 /path/to/skill/tools/interview_toolkit.py handoff --workspace /path/to/candidate
python3 /path/to/skill/tools/interview_toolkit.py record --workspace /path/to/candidate --kind fact --input /path/to/fact.json
python3 /path/to/skill/tools/interview_toolkit.py stage --workspace /path/to/candidate --stage practice --status waiting_for_user --pending-question "Which change would you test?"
python3 /path/to/skill/tools/interview_toolkit.py validate --workspace /path/to/candidate
python3 /path/to/skill/tools/interview_toolkit.py metrics --input /path/to/metric.json
```
Goals: inventory/explore/resume/prepare/mock/review/offer. Modes: standalone/workflow. Use --target for an already-selected role. init refuses to overwrite an existing state. record merges a supplied record; stage records progress, and status suggests a next action. These commands do not execute an LLM, generate career judgments or observe the candidate.

For a new session, `handoff` reports the pending question, review facts, matching current source excerpt when available, and affected output paths. It does not modify state or files. Resolve helpers relative to the actual Skill entry folder. Invoke `tools/interview_toolkit.py` from that folder or use its absolute path; the candidate workspace is separate.

Use `ingest --workspace ... --project P1 <files>` after explicitly recording P1. Use `ingest --workspace ... --replace-source S1 <one revised file>` after confirming which source it replaces. `inventory --workspace ...` shows registered project associations, source warnings, declared conflicts, and impacted paths. Unsupported or failed reads are visible in the latest intake coverage and do not replace the current source.

See the [claim audit contract](claim_audit.md) for `audit --workspace ... --artifact A1` and the completion requirements for a historical answer. See the [retest template](interview_retest_template.md) for the queue, pause, aid, completion, and source rules. These commands work with user-declared records and never generate an answer, assessment, or submission.

## Resume commands

```sh
python3 /path/to/skill/tools/interview_toolkit.py init --workspace /path/to/candidate --goal resume --mode standalone
python3 /path/to/skill/tools/interview_toolkit.py resume --workspace /path/to/candidate --input /path/to/request.json
python3 /path/to/skill/tools/interview_toolkit.py resumes --workspace /path/to/candidate
python3 /path/to/skill/tools/interview_toolkit.py resumes --workspace /path/to/candidate --target T1
```

Use the existing workspace if it is already initialized. Each mutation receives one JSON request. Use IDs and the current draft generation from the workspace. In these examples `F1` is a recorded fact and `T1` is a recorded target.

```jsonl
{"action":"edit","resume_id":"growth","base":0,"target_id":"T1","edits":[{"section_id":"projects","section_title":"项目经历","entry_id":"funding","text":"### 首入金漏斗\n- 梳理关键节点并与运营确认转化卡点。","fact_ids":["F1"]}]}
{"action":"confirm","resume_id":"growth","base":1,"entry_ids":["funding"]}
{"action":"assemble","resume_id":"growth","base":2,"revision_id":"V1","title":"候选人姓名"}
{"action":"select","target_id":"T1","resume_id":"growth","revision_id":"V1"}
{"action":"submit","target_id":"T1","submission_id":"S1","resume_id":"growth","revision_id":"V1","source_file":"/path/to/actually-sent.docx"}
```

Omit `target_id` when starting a general draft. Confirm only after the user approves the wording. Assembly creates a historical Markdown draft and returns the relative `revision.path` and `artifact_id`. Use the existing claim-audit process to review that exact body and the [Word exporter](resume_layout.md) to create a separate DOCX. A submission record represents a candidate-confirmed actual submission. The command copies available bytes; when the file is unavailable store the user's description as `external_ref`. Selecting a frozen submission accepts its `submission_id`. Use the current target's `handoff.resume` and `pending_retests` to continue work. A saved snapshot with `snapshot_matches: false` is missing or changed. Use the separately checked archived body and state that the exact delivered file cannot be verified. `pdf_bytes_only` records the PDF digest without a text comparison. For scoped retests, use the recorded `target_id`, optionally `round_id`, and the revision’s globally unique `artifact_id` as `resume_version_id` when that version is known.

## Fact and material inputs

Example fact input:
```json
{"id":"F1","text":"Drafted the requirements","status":"confirmed","source_ids":["SOURCE_ID_FROM_MANIFEST"]}
```
Replace the source id with actual evidence; add exact quote/location and contribution limits. The agent checks source support before recording, not afterward.
Metric input supports numerator/denominator/displayed_percent, or baseline/result/change_type/displayed_change. change_type is relative_percent or percentage_points. Unknown fields are not estimated; missing or non-finite values fail explicitly. Arithmetic tolerance is 0.05 percentage points.

Supported extraction: DOCX main paragraphs/top-level table cells; XLSX cells, stored formulas/cache, sheet metadata and merges; UTF-8 or BOM-marked UTF-16 CSV/TSV/TXT/Markdown. Source files are unchanged.
Not provided: recalculation, macro execution, external workbook fetching, legacy DOC/XLS parsing, PDF OCR, full Word headers/notes/comments/drawings or full spreadsheet display rendering. Use host readers/export and state actual coverage. Missing caches, omitted sections and truncation remain warnings; review before claiming completeness.
The manifest contains only this ingest batch; sources in toolkit-state.json retain the accumulated registry. Failed/unsupported parses are reported and not registered as successfully read evidence. No arbitrary folder crawl, network request, publication or global installation occurs.
