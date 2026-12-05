"""Replay a synthetic preferences migration against an in-memory SQLite store."""

import argparse
import sqlite3
from contextlib import closing


# The source increases version per customer for updates and deletions.
# A null channel carries a deletion and its version without a preference value.
DELIVERIES = (
    ("stream update", "c1", 3, "sms"),
    ("stream deletion", "c2", 5, None),
    ("exact redelivery", "c1", 3, "sms"),
    ("late snapshot", "c1", 2, "email"),
    ("late snapshot", "c2", 4, "sms"),
    ("older redelivery", "c1", 1, "push"),
)

CREATE_TABLE = """
CREATE TABLE preference (
    customer_id TEXT PRIMARY KEY,
    version INTEGER NOT NULL,
    channel TEXT
)
"""

NAIVE_WRITE = """
INSERT INTO preference (customer_id, version, channel)
VALUES (?, ?, ?)
ON CONFLICT(customer_id) DO UPDATE SET
    version = excluded.version,
    channel = excluded.channel
"""

VERSIONED_WRITE = NAIVE_WRITE + "WHERE excluded.version > preference.version"

EXPECTED = [("c1", 3, "sms"), ("c2", 5, None)]


def replay(write: str) -> bool:
    with closing(sqlite3.connect(":memory:")) as destination:
        destination.execute(CREATE_TABLE)
        for label, customer_id, version, channel in DELIVERIES:
            with destination:
                changed = destination.execute(write, (customer_id, version, channel)).rowcount
            stored = destination.execute(
                "SELECT version, channel FROM preference WHERE customer_id = ?",
                (customer_id,),
            ).fetchone()
            print(f"{label}: {customer_id} delivered v{version}, stored {stored}, rows changed {changed}")

        stored_rows = destination.execute(
            "SELECT customer_id, version, channel FROM preference ORDER BY customer_id"
        ).fetchall()
        valid = stored_rows == EXPECTED
        print(f"{'PASS' if valid else 'FAIL'}: expected {EXPECTED}, got {stored_rows}")
        return valid


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", choices=("naive", "versioned"))
    args = parser.parse_args()
    write = VERSIONED_WRITE if args.policy == "versioned" else NAIVE_WRITE
    return 0 if replay(write) else 1


if __name__ == "__main__":
    raise SystemExit(main())
