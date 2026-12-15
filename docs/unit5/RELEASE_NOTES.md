# Prepared release notes (not published)

## v0.2.0 - Unit 5 core implementation and testing
- Qualified rotating baseline and availability-aware least-open-ticket routing.
- Fixed-order ties, persisted explanations and atomic audit writes.
- Reject malformed workload counts in direct router calls.
- 38 tests pass in preparation environment; isolated router cases plus integration/web/database suite.
- Router 100% branch-aware coverage; package total 86%, with gaps visible in coverage report.
- Full simulation, performance comparison and fairness evaluation remain pending.

Suggested release tag: v0.2.0-u5-core-tested. Publish only against the reviewed commit, with the actual test/coverage evidence. Do not describe the Unit 3 setup commit as a previously tested implementation milestone.

## v0.0.1-design-baseline
Retrospective label for existing setup merge 088765ffe968dfbe3ab2ae046942e806fa7f0b88. Records source, docs and design folder setup only; no working implementation or tests claimed at that revision.
