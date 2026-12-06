# Shared toolkit records and handoff
Canonical truth boundaries are in [facts and state](evidence_and_state.md). Files are optional; use [local tools](toolkit_tools.md), host tools or a complete continuation summary. Never claim persistence that did not occur. Keep candidate data outside the installed Skill, source checkout and release tree.

## Version 1 schema
JSON containers sources, projects, facts, capabilities, targets, artifacts and observations are dictionaries keyed by stable id. workflow has goal, mode, target, current_stage and stages. Events record declared changes.
Source: id, kind(material/resume/user_statement/research/jd/generated), sha256, path or statement, extraction coverage, version and locators.
Fact: id, text, status(confirmed/resume_claim/inference/hypothetical/unknown/conflict), source_ids; optional project_id, metric, exact quotation/location and needs_review.
Capability: id, name, fact_ids, scope, assessment(provisional/observed), observation_ids and needs_review. Observed requires independent actual evidence.
Artifact: id, kind, fact_ids, source_ids, workspace-relative path, status(draft/complete/stale). Resume and spoken_answer are historical artifacts; teaching_sample is separate. A resume_claim in a completed historical artifact also needs its id in attributed_fact_ids.
Target: id, role and relevant JD/version/constraints; active=true selects workflow.target and deactivates other target records. Artifact target_id, when present, must reference a registered target. Switching targets preserves prior scoped outputs; changing a target's requirements marks its outputs stale without changing shared facts.
Observation: id, kind(practice/mock/real_interview), capability_ids, assistance(independent/prompted/demonstrated), excerpt; retain actual provenance and limits in additional fields.

## Update contract
Merge only supplied changes; preserve user notes, historical versions and submitted resume. Source-content changes flag linked facts/capabilities needs_review and mark dependent artifacts stale. Reconcile facts explicitly before regenerating impacted outputs. Do not overwrite original material or auto-rewrite user documents.
Source reclassification, path or statement changes also require dependent review. Source versions keep hashes and path metadata, not original file bytes; preserve original files separately. Fact needs_review is cleared only after explicit reconciliation, not merely by rereading the state file.
Generated material is not a primary source for historical confirmation. A failed source read stays a coverage gap. Confirmation and hash consistency do not independently prove factual truth.
Tools validate the declared schema and links, not whether every sentence in an external file is true or fully mapped.

## Stages
inventory/direction/target/resume/preparation/practice/review/offer use pending/in_progress/waiting_for_user/completed/skipped. Direct entry is allowed. Skipping needs a reason. Completed needs an actual delivered body or activity in the handoff.
Record artifacts delivered and practice observed separately. A pending question survives pauses/language switches. For full orchestration use [workflow](toolkit_workflow.md); a standalone call may stop after its requested output.

Stage records may include an exact `pending_question` while in progress or waiting. A completed or skipped stage clears it. The read-only handoff lists this question, review facts and their current source excerpts when an exact locator is available, and paths/IDs of stale artifacts. A current excerpt is inspection material; use it to reconcile the fact and revise only affected text. Existing state files without the optional field remain valid.

A resume workspace stores drafts, text revisions, per-target preparation selections and recorded submitted snapshots. Draft generations guard edits and confirmations; a revision uses the existing historical resume artifact and exact text hash. Markdown and submitted files are distinct paths. Users can keep multiple submissions per target. Read-only handoff may identify a unique submitted version, a user selection, ambiguity or unavailability. Existing workspaces do not require a résumé stage or submission to resume preparation. See the [résumé workflow and handoff](resume_workflow.md).

Scoped retests may declare a target and round plus a résumé revision reference. A target-scoped handoff exposes its pending retests separately from the legacy stage prompt. Select the round explicitly if more than one applies.

Source records may declare explicit project_ids. A replacement file can retain a source ID and produce a new version without merging similarly named files from different projects. For facts with several evidence fragments, register evidence_locations containing source_id and locator pairs. See [claim audit](claim_audit.md) for the finalized historical artifact contract. Older historical artifacts without an audit load as drafts flagged for review; their saved state and document contents remain unchanged on read.
