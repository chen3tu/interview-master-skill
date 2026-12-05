# Backend migration with out-of-order delivery

Synthetic engineering work sample for backend roles involving data migration and reliability. It uses one local SQLite destination. In a formal mock, give the task and the input trace, then wait for the candidate's answer. Show the runnable comparison during coaching or debrief.

## Task and constraints
Move notification preferences from store A to store B while writes remain available. The synthetic workload peaks at 200 writes per second. A is authoritative initially. When B starts serving reads, its data may lag by up to five seconds. Confirmed source writes must survive migration without loss. Both stores support a per-customer version field, and A increments it for every change and deletion. Snapshot and stream deliveries can interleave and replay. You can change application code. The stores cannot commit a shared transaction.

The current destination write uses the customer ID as primary key. For a conflict it assigns the incoming version and channel to the existing row. A delivered `NULL` channel represents a deletion at that version. Walk through what B stores after each delivery, implement or describe the correction and give a verification and cutover plan.

| Delivery | Customer | Source version | Channel |
|---|---|---:|---|
| Stream update | `c1` | 3 | `sms` |
| Stream deletion | `c2` | 5 | `NULL` |
| Exact redelivery | `c1` | 3 | `sms` |
| Late snapshot | `c1` | 2 | `email` |
| Late snapshot | `c2` | 4 | `sms` |
| Older redelivery | `c1` | 1 | `push` |

## Observable failure and correction

Use the [source fixture](backend_migration_fixture.py) from the toolkit root. Both commands run the same inputs against an in-memory destination. The script prints the stored version and channel after every delivery and checks the final state.

```sh
python3 references/examples/backend_migration_fixture.py naive
python3 references/examples/backend_migration_fixture.py versioned
```

The naive write sets `c1` back to version 2 on the late snapshot and to version 1 on older redelivery. The version-4 snapshot restores the deleted channel for `c2`. Exit 1 signals the violated invariant. Review `NAIVE_WRITE`, `DELIVERIES` and the stored outputs to trace the failures.

`VERSIONED_WRITE` adds `WHERE excluded.version > preference.version` to the destination's conflict update. The version check and data update are one statement. Every delivery for each customer can advance the stored version or leave it unchanged. The exact redelivery does nothing under the source invariant that each customer-version pair identifies a single value. Keep the version-5 tombstone so the stale snapshot cannot restore the channel. The corrected mode ends with `c1` at `(3, 'sms')` and `c2` at `(5, None)` and exits 0. A serving read treats a null channel as deleted. If different payloads ever arrive for the same customer and version, surface the source invariant violation in reconciliation rather than picking a winner by arrival time.

## Reference design
Capture each acknowledged change durably in A. Use a transaction that commits the preference change and a replay record together when A supports it. Otherwise choose a supported durable change-capture mechanism and verify its commit and replay guarantees. Uncoordinated dual writes leave a gap if one write succeeds and the other fails.

Apply the snapshot and stream to B with the same conditional update. Checkpoint progress after the destination commits, and make redelivery harmless. Monitor checkpoint age, lag, failures and reconciliation discrepancies.

Backfill a consistent snapshot or record a change-log position that permits reconciliation with concurrent writes. A newer streamed update must not be overwritten by older backfill data. Reconcile logical records and invariants, not just row counts.

Stages:
1. Instrument current behavior and test recovery.
2. Backfill and continuously apply changes while A remains authoritative.
3. Shadow reads from B; compare normalized values without affecting user responses.
4. Canary reads with a fallback; watch correctness and lag.
5. Change write authority only after a defined compatibility/recovery plan and verified catch-up.

## Invariants and validation
A confirmed write is durably represented in the source and replay path. B must converge within the required lag before and while serving reads. Test worker crash between commit and checkpoint, stale snapshot, exact replay, deletion, partial outage and backlog growth. In acceptance, exercise the 200 writes/second assumption and compare versions and normalized values including tombstones at a common source watermark. The fixture covers replay and ordering on a small trace. Production capacity, capture reliability and recovery need separate checks.

Accept cutover after reconciliation shows zero unresolved value, version or deletion discrepancies, measured lag stays within five seconds under representative workload, and the owning team has exercised rollback. Use workload evidence to set the duration of the trial. Alert the on-call owner on reconciliation failure or lag over five seconds and route reads back to A while it is authoritative.

## Alternatives and rollback
A valid alternative takes a consistent snapshot at a recorded source position, completes its load into B while A serves traffic, then replays strictly from that position. It requires sufficient change-log retention for the full backfill, a replay path that catches up faster than incoming writes, and fresh reconciliation before B serves reads. A source write pause could simplify synchronization if availability requirements later change. Keeping A authoritative longer reduces cutover risk and retains operating cost.

Before B accepts independent writes, routing reads back to A can be simple. After authority changes, rollback needs a verified reverse/synchronization path or a controlled recovery procedure. Do not promise "just switch back" and lose B-only writes.

## Spoken demonstration

“The trace shows one customer losing their fresh preference and another having a deleted preference restored. Both the snapshot and stream need the same atomic version check in B, and a deletion needs to carry its version so older deliveries can be rejected. I would durably capture writes while A is authoritative and checkpoint replay after the destination commits. Before B serves reads, I would verify catch-up under the stated workload and reconcile values, versions and deletions at a common point in the source log. If B later accepts its own writes, rollback must preserve them.”

## Two adaptive follow-ups

Ask one at a time after the initial answer. Use the scoring cues in review.

1. **Failure boundary.** “The consumer crashes after B commits the version-5 deletion and before the source checkpoint is recorded. What happens on restart, and which assertions would you verify?” Look for replay of the same version, preservation of the tombstone through older deliveries, and checkpoint advancement only after durable application. Candidate may add this delivery order to the fixture.
2. **Operational decision.** “The lag dashboard is green, but a shadow read returned a preference A had deleted. Would you move reads to B today? What would let you safely proceed or revert?” Look for keeping A authoritative, comparing versions and deletion states at a common watermark, correcting and replaying the affected scope, and defining what recovery means after B accepts writes.

## Independent transfer retest

After coaching, pose this fresh constraint and wait for an independent answer. “B's serving table compacts tombstones after 24 hours. The replay system can still redeliver an update for 30 days. Where would you retain the version needed to reject it, how would the applier use that version, and what new delivery trace proves your design?”

Score the actual answer against the changed constraint. Look for a durable per-customer watermark or authority check that survives compaction, covers both paths through the replay horizon, and cannot race the data write. A distinguishing test compacts the version-5 tombstone, sends an older version-4 update and observes no live row, then sends a legitimate newer version-6 update and observes it applied. Keep the retest pending until the candidate responds. Cite their code, trace or verbatim reasoning and record the assistance level.

## Rubric

- Junior traces the two concrete failures and preserves the latest state in the exercise.
- Independent explains atomic version checks, durable replay and how reconciliation detects a discrepancy.
- Senior weighs availability, capacity, cutover authority, safe rollback and operational ownership under the stated constraints.
