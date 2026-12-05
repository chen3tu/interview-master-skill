# Interview Toolkit v5 Implementation Plan

> For implementer: use superpowers test-first execution. Each task writes failing behavior tests, runs RED, implements minimum code, runs GREEN, then receives specification and quality review.

**Goal:** Deliver standalone task skills and a resumable interview workflow grounded in work documents and shared evidence.
**Architecture:** Keep the interview-master entrypoint compatible; add six task entries, shared references, an optional standard-library toolkit, and self-contained full/module ZIP exports.
**Tech Stack:** Markdown Agent Skills, Python 3.10+ standard library, unittest, ZIP/XML, JSON. No compulsory service or package installation.

Design: [upgrade design](../specs/2026-11-06-interview-toolkit-design.md).

Execution status: [task ledger](../../../tasks/toolkit-v5.md). Implementation and deterministic validation are complete for the local alpha candidate. Live model behavior and independent review remain unvalidated for the reasons in the [candidate report](../../../evals/toolkit/validation-report.md); they are not counted as passed.

## T01 — Material extraction
Files: tools/toolkit/materials.py; tests/test_materials.py.
1. Build synthetic DOCX/XLSX in temporary directories, test exact text/locator/formula/cache/hidden sheet and unsupported/error behavior; run python3 -m unittest discover -s tests -p test_materials.py -v and record expected missing-module failure.
2. Implement extract_material exactly as the design API; never execute Office content or change input bytes; bound ZIP/XML processing.
3. Test missing/shared/inline strings, merged cells, malformed input, resource limits, external links, and source hash stability.
4. Run GREEN and report code/tests/limits. Assigned implementer owns only these two files.

## T02 — Shared state and workflow engine
Files: tools/toolkit/state.py; tests/test_toolkit_state.py.
1. Write tests for init goals, arbitrary stage entry, unknown goals, fact reference rejection, transactional upsert, explicit provenance, observed vs assisted capability, source/fact-change invalidation and atomic round-trip.
2. Run python3 -m unittest discover -s tests -p test_toolkit_state.py -v; confirm RED.
3. Implement design API with id dictionaries and no overwrites on failure. Unknown and conflict remain explicit. Complete packet progress never manufactures observations.
4. Run GREEN; report failures found and final APIs. Assigned implementer owns only these two files.

## T03 — Metrics and CLI
Files: tools/toolkit/metrics.py; tools/interview_toolkit.py; tests/test_toolkit_cli.py; tests/test_metrics.py.
1. Test 15→17 percentage points vs relative percent, zero baseline and missing data before implementing metric calculation.
2. Test init, ingest, JSON record, state transition, validation and status in an isolated temporary user workspace before writing CLI dispatch.
3. Implement help/error exits and atomic writes. Keep user workspace outside installed Skill; scan only explicitly supplied files.
4. E2E tests read Office fixtures, register sources, enter preparation directly with target, preserve unknowns, mark stale after correction, and refuse invalid final historical claims.

## T04 — Standalone modules and workflow contracts
Files: SKILL.md; six skills/interview-*/SKILL.md; references/toolkit_workflow.md; references/material_intake.md; references/capability_inventory.md; references/career_direction.md; references/project_expression.md; references/toolkit_state.md; references/toolkit_tools.md.
1. Write package/routing contract tests that fail until module entries and reachable references exist.
2. Author task-specific inputs, useful outputs, fact boundaries and handoff. Single task never starts whole intake. Complete workflow handles known/unknown goals and actual user pauses.
3. Link existing evidence, modes, evaluation, roles, salary and deliverables; avoid duplicate canonical rules.
4. Run validators and review complete request→artifact→practice→debrief paths.

## T05 — Self-contained full and module exports
Files: scripts/build_release.py; scripts/validate_repository.py; tests/test_build_release.py; tests/test_validate_repository.py.
1. Add RED tests for full toolkit package, independently installable module with rewritten links, bundled optional tools, missing/escaping links, symlinks and deterministic output.
2. Implement payload allowlist SKILL.md + references + optional skills/tools; do not include user workspaces/tests/research.
3. Add --module selector, archive name and root; default existing build_release signature remains compatible.
4. Build twice, compare SHA256; unzip every package and validate links plus run optional CLI. Never overwrite installed global Skill.

## T06 — Integration, docs and candidate validation
Files: README.md; README.en.md; CHANGELOG.md; docs/migration-v5.md; docs/toolkit-usage.md; tasks/toolkit-v5.md; evals/toolkit/*; .github/workflows/validate.yml.
1. Add synthetic cross-document case with goal/result mismatch, team vs personal contributions and no JD; retain source and fact declarations.
2. Run unit tests, compile, repository validator, full/module release validation and CLI integration.
3. Run bounded actual-host examples if available; save real inputs/outputs and distinguish structural/script/host/model evidence.
4. Obtain spec review then code-quality review, fix consequential findings and rerun affected checks.
5. Record completed scope and limits. Commit reviewable local changes only; pushing/PR/release remains separate.

## Definition of done
Six independent entries and a unified workflow are usable from self-contained candidate archives; sources and state round-trip; no unsupported history is promoted; all legacy and new deterministic checks pass; documentation and reports accurately state live-host coverage. No mandatory paid service, new UI, automatic external actions or global installation.
