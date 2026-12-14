"""Synthetic fixture test for the later_inventory / data_consistency_issue guard.

Real data can never reach the "later_inventory < 0" branch in app.py: total_inventory,
earlier_inventory, and same_month_inventory come from mutually-exclusive SUM(CASE...)
partitions of one SQL query's row set (see db/reconcile.py, which empirically confirms
0 mismatches across every real snapshot/category combination). This script therefore
validates the guard logic directly with synthetic inputs instead, since it cannot be
exercised through the live app or real data.

This mirrors the exact arithmetic in app.py (search for "data_consistency_issue"):

    later_inventory = None
    data_consistency_issue = False
    if earlier_inventory is not None and same_month_inventory is not None and total_inventory is not None:
        later_inventory = total_inventory - earlier_inventory - same_month_inventory
        if later_inventory < 0:
            data_consistency_issue = True
            later_inventory = None

If that logic in app.py ever changes, this mirror must be updated to match.
"""


def compute_later_inventory(total_inventory, earlier_inventory, same_month_inventory):
    later_inventory = None
    data_consistency_issue = False
    if earlier_inventory is not None and same_month_inventory is not None and total_inventory is not None:
        later_inventory = total_inventory - earlier_inventory - same_month_inventory
        if later_inventory < 0:
            data_consistency_issue = True
            later_inventory = None
    return later_inventory, data_consistency_issue


CASES = [
    # (description, total, earlier, same_month, expected_later, expected_issue)
    ("normal consistent split", 100, 60, 10, 30, False),
    ("boundary: earlier + same_month exactly equals total", 100, 70, 30, 0, False),
    ("inconsistent: earlier + same_month exceeds total (corrupted/duplicated row)", 100, 70, 40, None, True),
    ("missing total_inventory (no data) does not falsely flag an issue", None, 60, 10, None, False),
    ("missing earlier_inventory (no data) does not falsely flag an issue", 100, None, 10, None, False),
]


def run():
    failures = []
    for description, total, earlier, same_month, expected_later, expected_issue in CASES:
        later, issue = compute_later_inventory(total, earlier, same_month)
        ok = later == expected_later and issue == expected_issue
        status = "PASS" if ok else "FAIL"
        print(
            f"[{status}] {description}: "
            f"total={total}, earlier={earlier}, same_month={same_month} "
            f"-> later_inventory={later}, data_consistency_issue={issue} "
            f"(expected later_inventory={expected_later}, data_consistency_issue={expected_issue})"
        )
        if not ok:
            failures.append(description)

    print()
    if failures:
        print(f"{len(failures)} of {len(CASES)} case(s) FAILED: {failures}")
        raise SystemExit(1)
    print(f"All {len(CASES)} case(s) PASSED.")


if __name__ == "__main__":
    run()
