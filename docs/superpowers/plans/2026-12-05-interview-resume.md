# Interview Resume Implementation Plan

> **For agentic workers:** Use subagent-driven-development or executing-plans. Steps use checklist syntax.

**Goal:** Add the independently installable Resume Skill, editable Word export and resume-to-interview handoffs.

**Architecture:** Preserve the shared workspace and historical claim audit. Persist independently addressable resume revisions and submitted snapshots. Keep Word rendering downstream from the approved body; use a host renderer only for visual verification.

**Tech Stack:** Python 3.10+ standard library, Markdown Agent Skills, OOXML DOCX, unittest.

**Spec:** [Interview Resume Skill](../specs/2026-12-05-interview-resume-skill-design.md) and [workflow](../specs/2026-12-05-resume-workflow-design.md).

## Global constraints

User-provided material is evidence. Preserve originals, confirmed text, frozen submissions and previously recorded answers. Older state must read without mutation. All packaged references are relative. Tests use synthetic materials.

## Tasks

- [x] Implement a resume stage, optional versioned workspace records and Resume CLI. Verify scoped revisions, compare-and-save, stale material handling and byte-preserved submitted snapshots.
- [x] Implement standard and simple template DOCX export. Verify ZIP integrity, editable text, ordering, hyperlinks, target layout and fallback for unsupported templates.
- [x] Implement Resume entrypoint, shared routing and packaging. Verify seven standalone builds, links, workflow direct routes and compatibility with the existing v5 Skill names.
- [x] Scope active practice sessions and retests by target and optional round. Verify two pending retests can coexist and that older unscoped sessions can still be resumed.
- [x] Run synthetic end-to-end CLI and actual Skill host checks where available. Document the real visual review evidence, any unsupported environments and the final acceptance state.

[Acceptance results](../../../evals/toolkit/resume-acceptance.md)
