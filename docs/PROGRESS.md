# Unit 4 implementation status

Prepared December 7, 2026. This source package has not been pushed into the student's GitHub repository and has not been run on the student's workstation yet.

## Implemented and exercised in this workspace

- Local Flask web application with generated local demo accounts, password hashing, role-checked routes and CSRF-protected forms.
- Three-category intake with ID validation, pure rotation and workload routing, deterministic ties and explicit review status.
- Fresh reads after BEGIN IMMEDIATE, bounded lock acquisition retry, persisted explanations and atomic assignment/business audit writes.
- Coordinator assignment with eligibility checks and required reason, synthetic duty controls, technician-only views and direct access denial.
- Live environment/database page and architecture/module-status page.
- Pytest suite, including forced audit failures and concurrent two-connection assignments.

The test-results XML in this folder records an actual workspace run. Rerun the suite on your own computer before narrating a test result. The local environment is Linux/Python 3.12. Windows launcher and Windows instructions are supplied but have not been executed on your Windows computer. HTTP flows were exercised through Flask's test client. A graphical browser check could not run in this workspace because a browser executable was unavailable; rehearse the exact README sequence on your computer before recording.

## Planned / not claimed

- Event-driven eight-hour simulation, duty interval schedules and automatic 15-minute reviews.
- Service completions and the 30 paired seeds per scenario.
- Delay percentiles, run-end unreached counts, comparative fairness metrics and evaluation exports.
- Hosted production deployment and executed GitHub Actions CI/CD.
- Exhaustive security testing or measured NFR performance benchmarks.

## Requirements trace

FR1 intake validation; FR2 rotation/pointer persistence; FR3 eligible minimum-count choice and review; FR4 coordinator-only reassignment/reason; FR5 persisted decision and history; FR8 technician-only reads are covered in initial form. FR6 timed simulation and FR7 paired evaluation remain planned. NFR3 transactional failure/concurrency and selected NFR4 security cases are tested; NFR1 performance, NFR2 walkthrough acceptance, NFR6 scale and NFR7 comparative fairness still need their planned measurement. No Unit 3 target is relabeled as passed without evidence.
