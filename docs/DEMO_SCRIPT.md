# Unit 4 recording plan — target 6 minutes 30 seconds

Use this with the working local prototype. Rehearse once without recording; use your own natural wording. The 5–7 minute target fits inside the assignment's absolute 5–8 minute limit. The schedule below includes the ID segment, leaving just over 6 minutes for the system demo. Do not read the action notes aloud.

## ScreenPal and identity check

Use the desktop ScreenPal recorder on your Windows computer: https://screenpal.com/screen-recorder . The course's linked Android tutorial is a mobile tutorial; you can use the desktop recorder to capture your computer demo. Review the course tutorial as instructed. Select screen plus webcam and microphone. Frame the browser and your editor/terminal, and test audio first. Enlarge the webcam for the identity segment, then reduce it without stopping the recording. Hold your government-issued ID clearly toward the camera for about 7 seconds. Check focus and readability by replaying a short practice clip. Submit the identity recording only through the official course assignment; do not put it in the public project repository or send your ID to ChatGPT.

## Before you press Record

- Follow README.md and launch the app. Test both accounts. Close the credential file before recording.
- Prepare the fresh fixture: T01=3 access tickets, T02=1, T03/T04 on duty, T05/T06 off duty. Use the README reset instructions after rehearsing if necessary.
- Open the app, a terminal at the project root, and your editor showing requirements.txt, router.py and store.py.
- Have your generated passwords ready privately; do not show or narrate them. Password fields mask input.
- Run `.venv\Scripts\python.exe -m pytest -q` before recording; only state a pass result if your own run passes.

## 0:00–0:20 — Introduction and identity (10 points)

**Action:** Face the webcam, introduce yourself, then hold your ID steadily for 7 seconds. Do not stop recording before proceeding to the demo.

**Say:**

“Hello Professor Khanapur. My name is Yohannes Gessese, and this is my MSIT 5910 Unit 4 identity verification and initial system demonstration. I will now show my government-issued ID.”

[Hold ID. Lower it. Switch attention to your screen.]

## 0:20–0:55 — Project purpose, users and modules

**Action:** Show the coordinator login, then sign in and show Requests & team.

**Say:**

“My project is Improving IT Service Request Routing With Availability and Workload Data. It addresses the initial handoff of a correctly categorized request to a qualified technician. The target users are service-desk coordinators and technicians. This initial version includes authentication, validated intake, routing, coordinator review, SQLite storage, and an audit history. All names and requests are fictional. I am demonstrating working features, not reporting evaluation results.”

## 0:55–1:50 — Development environment

**Action:** Show your editor's project tree and requirements.txt. Show a terminal at the project root. You can show the setup commands in the README rather than reinstall dependencies during the recording. Run `.venv\Scripts\python.exe --version`. Show the running server's loopback address. Open the app's Environment page.

**Say:**

“The implementation uses Python, Flask and SQLite. The source, tests, documentation and design files have separate folders. The launcher creates an isolated virtual environment, installs the recorded requirements, and installs the local package. I start the application with python dash m routing_demo. It runs on my own computer at 127.0.0.1. This Environment page reads the runtime versions and queries the actual database tables. That confirms the database connection; it is not a static mockup. Local account passwords are generated at first startup and stored as hashes in the database.”

## 1:50–3:00 — Core functionality 1: intake and explained routing

**Action:** On Requests & team, point out T01=3 and T02=1; T05/T06 off duty. Create DEMO-001 / Account access / default workload rule. Open its stored explanation and CREATE audit row.

**Say:**

“Here is the synthetic starting workload. T01 has three open access tickets, and T02 has one. T05 and T06 are also qualified for access work but are off duty. I am submitting DEMO-001 in the account-access category using the workload rule. The result is T02. The rule first filters qualifications and duty, then compares open-ticket counts. It uses fixed technician order for ties. This explanation records the counts before this assignment, so it remains understandable even when the queue changes. The ticket and CREATE audit entry are saved in the same transaction. The baseline rotation is implemented too, but this small demonstration is not a controlled comparison of the two methods.”

## 3:00–4:20 — Core functionality 2: exception handling and coordinator override

**Action:** Return to team view. Turn T03 and T04 off duty; T05/T06 remain off. Create DEMO-002 / Network support / default workload rule. Show Coordinator review. Return to team view, turn T03 on, reopen DEMO-002, select T03, enter “Duty restored; qualified coverage is available.” Save and show both audit rows.

**Say:**

“I will now remove on-duty network coverage using these synthetic duty controls. When I submit a network request, the system records a review status instead of selecting someone unsuitable. The request remains unassigned. I will restore T03, who is qualified for network support, and make a coordinator assignment with an explicit reason. The server checks the role, qualification and current duty state again. The stored result now identifies T03, and the history contains the original review decision and the later reassignment. The update and its audit entry commit together.”

## 4:20–5:05 — Authentication and access restrictions

**Action:** Sign out. Sign in as technician. Show only T01's tickets and the absence of coordinator controls. In the address bar visit http://127.0.0.1:5000/tickets/DEMO-002 (use your chosen port if different). Show Access denied. Sign out and return as coordinator.

**Say:**

“The technician account is linked to T01. It can see only T01's assigned tickets and cannot use the coordinator's intake or reassignment controls. Hiding controls is not the only protection: this direct request for T03's ticket is rejected by the server. Rejected access is recorded separately from the business audit, without changing an assignment.”

## 5:05–5:50 — Architecture guiding implementation

**Action:** Open Architecture, then briefly show router.py and store.py in your editor.

**Say:**

“The design separates a routing decision from a database write. The router is a pure function with no Flask or SQLite dependency. The assignment service begins an IMMEDIATE transaction before reading workload, calls that function, and stores the ticket, explanation and audit together. This keeps the decision testable while protecting concurrent writes from stale counts. The module-status page maps the implementation to our Unit 3 design. Manual duty controls are implemented, but the scheduled simulator and paired-run evaluation remain planned.”

## 5:50–6:30 — Test evidence, limits and conclusion

**Action:** Show your actual pytest result in a second terminal. If time permits, point to the rollback and two-connection tests. End on Requests & team or Architecture.

**Say:**

“These automated tests check routing, validation, role restrictions, rollback after an audit failure, and competing database connections. The result on screen is from this test run. Tests use temporary synthetic databases, separate from the demonstration. This initial version validates the path from intake to an explained, persisted assignment and controlled review. The eight-hour scenarios, full timing and fairness comparisons, and automated CI/CD runs are later work. Transactions protect integrity, but do not by themselves prove fairness or production readiness. Thank you.”

## Final check before submission

Replay the complete recording. Confirm that your face and readable ID appear for 5–10 seconds, your narration is audible, both working workflows are visible, the environment is demonstrated, and the architecture link is explained. Check the final duration: aim near 6:30; the assignment requires at least 5 and no more than 8 minutes. Follow the LMS's accepted video/upload/link method and check the final submission confirmation. This ZIP and script are preparation materials; they do not replace the required video.
