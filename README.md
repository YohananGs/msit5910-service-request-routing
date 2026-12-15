# MSIT 5910 — Unit 5 core routing milestone

Local Flask/Python/SQLite prototype prepared for Yohannes Gessese's system demonstration. All tickets, workload and technicians are synthetic. Initial implementation only: no measured routing improvements or full simulation results.

## Start on Windows

1. Extract this entire ZIP into a local folder (not inside the ZIP viewer).
2. Install Python 3.12 from https://www.python.org/downloads/windows/ if needed. Include the Python launcher when installing. Internet is needed for initial dependency installation.
3. Double-click **start_demo.bat**. A terminal creates `.venv`, installs requirements and starts the app. Keep the terminal open.
4. Open **instance/demo_credentials.txt** in Notepad to find the two generated local account passwords. Do not record this file or commit it to Git.
5. In your browser, open **http://127.0.0.1:5000**. Sign in as `coordinator` using its generated password.
6. Press Ctrl+C in the terminal to stop. Running the launcher again preserves the same database.

Manual alternative in a terminal opened at this folder:

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m routing_demo --init
.venv\Scripts\python.exe -m routing_demo
```

If `py` is missing but `python --version` works, use `python -m venv .venv` for the first command. Python must be >=3.10. If port 5000 is busy, start with `--port 5050` and visit http://127.0.0.1:5050 instead. Startup errors remain visible in the terminal. Do not enable debug or expose this development server beyond your computer.

## Before recording: rehearse this exact sequence

Fresh fixture: T01 has 3 open access tickets; T02 has 1; T03/T04 are on duty; T05/T06 are off duty. If you have already rehearsed, stop the server and move the entire `instance` folder to a backup location outside the project, then restart. The application will generate a new database and new passwords. This resets only this fictional demo; never substitute a real business database.

1. Sign in as coordinator. On Environment, inspect live Python/Flask/SQLite versions and the successful database connection.
2. On Requests & team, create **DEMO-001**, category **Account access**, default workload rule. Expected: **T02**, because T01 has 3 and T02 has 1 open tickets before assignment, while T05/T06 are off duty. Inspect the stored reason and CREATE audit entry.
3. Return to the register and click **On duty** for **T03** and **T04** to turn both off. T05/T06 are already off. There is now no on-duty network coverage.
4. Create **DEMO-002**, category **Network support**, default workload rule. Expected: **Coordinator review**, with no assignee.
5. Return to the register and click **Off duty** for **T03** to turn T03 on. Open DEMO-002, choose T03, and enter `Duty restored; qualified coverage is available.` Save. Expected: T03, a stored override explanation, and CREATE plus REASSIGN audit rows.
6. Sign out and sign in as `technician`. Only T01's starting tickets appear; DEMO-001/T02 and DEMO-002/T03 are absent. This role has no intake, duty or override forms. A direct visit to `/tickets/DEMO-002` is denied by the server.
7. Sign back in as coordinator and show Architecture. M1–M6 have initial implementations; M7 event simulation and M8 paired evaluation remain planned.

Do not mix baseline and proposed-rule requests in a comparative experiment using this one shared demo database. The baseline is available for functional inspection only; controlled isolated runs are later work.

## Run tests in a second terminal

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Tests use separate temporary databases, never the running demonstration database. They cover eligibility, fixed ties, baseline pointers, missing coverage, coordinator overrides, invalid inputs, idempotent retries, hashed passwords, access control, CSRF, login throttling, logout invalidation, audit rollback, concurrent requests and the web review flow. Match the count to YOUR actual output before narrating a passing result.

## Folder map / design alignment

- `src/routing_demo/router.py`: M4 pure routing decision.
- `src/routing_demo/store.py`: M5 repository / atomic transactions and M6 business audit.
- `src/routing_demo/__init__.py`: M1 browser routes, M2 authentication / authorization, M3 intake; separate security log.
- `src/routing_demo/templates` and `static`: self-contained UI, no external web assets.
- `tests`: automated tests using synthetic fixtures.
- `docs`: demonstration plan, current progress, test evidence and source notes.
- `design`: Unit 3 architecture sources supplied for reference; module status in the app identifies implemented and pending portions.
- `instance`: created at first run; SQLite database, generated session key, demo credentials and security log. Ignored by Git and excluded from the ZIP.

The original diagram describes the planned complete capstone. The Unit 4 application implements only its initial vertical path. Current duty switches stand in for duty-state input; interval schedules, timed coordinator reviews, simulated completions, 30 paired seeds per scenario, percentile timing, fairness comparisons and CSV evaluation exports are NOT implemented here.

## Version-control handoff

This package has not been pushed to GitHub. Copy its source/configuration files into the existing repository's **development** branch. Preserve the existing history and Master-Yohannes branch. Suggested commit: `feat: add initial local routing prototype and acceptance tests`. Inspect the diff, run tests, and create a pull request into **Master-Yohannes**. Commit code, tests, requirements and documentation together. Never add `instance`, `.venv`, demo credentials, a government ID, or the identity recording to the public repository.

## Security and limitations

This is a loopback-only educational development server, not production deployment. It uses hashed passwords, role checks, parameterized SQL, CSRF tokens, session expiry/revocation, a five-failure login cooldown, and atomic assignment/audit writes. Application tests verify specific cases, not exhaustive security. The local database owner can alter records outside the app. Device encryption and OS file permissions remain workstation responsibilities. There are no real users or workplace records.

## Unit 5 validation

See docs/unit5 for the isolated unit cases, original failing boundary tests, corrected results, coverage, and publication status. Install requirements-test.txt for coverage measurement. Counts and versions in docs/unit5/evidence describe the preparation environment; rerun locally to obtain Windows-specific evidence.
