# Historical claims audit

Deliver a usable draft first. Attach a small claim table beside the spoken or submitted copy. Include every consequential historical claim about role, scope, action, recorded result, or causal effect. Break up a sentence that makes multiple claims and audit each part. Teaching scenarios and hypotheses are clearly labeled apart from the history.

| Claim as it appears | Type | Evidence and source position | Review result |
|---|---|---|---|
| I coordinated the enrollment fields and accepted the delivery. | Action | F1, PRD paragraph 2, exact ownership wording | Supported only for those actions |
| Cohort conversion rose from 15% to 17%. | Result | F2, ledger cells B2 and C2, matching cohort window | Observed change of 2 percentage points |
| My change caused 200 extra depositors. | Causality | Before/after counts alone, concurrent mix change, no control | Pending. Remove from historical final wording |
| The entire growth platform shipped. | Scope | F3, PRD paragraph 3 records planning | Conflict. Correct the statement and keep the contested original in draft notes |

Check context as well as arithmetic. A goal does not count as actual outcome. A stable document digest does not prove that a source supports the claim. Candidate wording and team delivery require separate evidence. A holdout or comparable design is needed for identified uplift; a raw count difference remains an observation.

## Optional state and file checks

Save a user-approved Markdown or plain-text answer. Determine the SHA-256 of its exact bytes. Store its workspace-relative path, kind and fact IDs. For reviewable source positions use a fact's single locator or an `evidence_locations` list of `{source_id, locator}` pairs. For host-read original documents without stored segments, one directly inspected source can have a manual `locator` and exact `quote` on its fact. For an explicit user statement use the actual statement text.

Set `claim_audit` on the artifact as follows:

```json
{
  "document_sha256": "64 lowercase hex digits from the exact document",
  "coverage_reviewed": true,
  "claims": [
    {"text": "Exact words in the answer", "category": "action", "verdict": "supported", "fact_ids": ["F1"]}
  ]
}
```

Categories are role, scope, action, result, causality. Verdicts are supported, pending and conflict. Only a full review of the content warrants `coverage_reviewed: true`. A historical final record needs supported rows with located current sources and a matching text version. Existing pending or conflicting lines are useful in draft. To finalize, correct or remove unsupported text, review the new version, and register an updated audit. Reopening stale content requires a fresh review. A DOCX/PDF delivery may use a reviewed Markdown original as its source view. Cross-format semantic comparisons require separate review.

Run `audit --workspace <workspace> --artifact <ID>` to see rows, source excerpts, and whether the current file matches the reviewed version. Run `validate` to check finalized text files as well as state. The tools check the declared structure, existence and versions. The agent or user reviews completeness and actual source support. If file tools are unavailable, deliver the draft and the same readable evidence table in chat.
