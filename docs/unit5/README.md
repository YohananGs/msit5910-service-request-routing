# Unit 5: implementation and validation evidence

## Completed locally
- Preserved qualified rotation baseline (ignores duty/workload) and qualified/on-duty minimum-open-ticket rule, with fixed-ID ties.
- Added 12 isolated router cases. Together with 26 existing integration/web/database cases, 38 tests pass.
- A failing boundary test demonstrated acceptance of negative, fractional and Boolean workload values. Router validation now rejects them. See evidence/router_before_fix.txt and evidence/final_tests.txt.
- Branch-aware coverage includes the entire package, including the untested startup entry point. Router: 100%; package combined statement/branch score: 86%. Coverage does not prove correctness or fairness.

## Reproduce
From project root, install requirements-test.txt, then run:
```
python -m pip install -r requirements-test.txt
python -m coverage run --branch --source=routing_demo -m pytest -q
python -m coverage report -m
python -m coverage json -o docs/unit5/evidence/coverage.json
```
Use PYTHONPATH=src on POSIX or install the package with `python -m pip install -e .` first. The evidence in this folder was generated in the preparation environment, not the student's Windows machine. Earlier Windows result: 26 passed. New Windows verification remains to be performed.

## Test scope
`test_router_unit.py`: isolated pure-function unit tests using dictionaries, no database or web requests. Black-box expected-output and invalid-input cases plus white-box empty-eligibility, wraparound, tie and validation branches.
`test_demo.py`: database/service integration and Flask request tests, including coordinator permissions, technician isolation, CSRF, idempotency, rollback and two concurrent connections. Do not label the whole suite isolated unit testing.

## Instructor feedback: effort and fairness
Keep the original count rule unchanged so the planned baseline/proposed comparison remains interpretable. `ESTIMATES` currently assigns provisional 15/30/45-minute effort by category, not technician-specific measured complexity. A count-only rule can conceal unequal effort. During Unit 6 evaluation report assignment shares, estimated effort per on-duty hour for similarly qualified technicians, and hourly spread of outstanding effort alongside ticket-count spread. Include eligibility/duty exposure and unreached tickets; no fairness improvement or outcome is claimed at Unit 5. These diagnostics cannot guarantee protection against repeated assignments to faster technicians. An effort-based routing rule would be a separately named third method requiring its own tests and evaluation.

## Publication status
Remote source was inspected at setup commit 088765f. Local branch unit5-core-testing holds this implementation. Publishing, merging through development, annotated milestone tags and GitHub releases are NOT completed yet. Do not claim Part C complete until remote evidence is verified.
