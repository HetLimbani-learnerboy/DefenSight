# DefenSight assignment for Anuj

Work on the exact personal branch Anuj in your own DefenSight checkout. Check git status -sb, fetch origin and inspect existing changes first. Preserve all in-progress work. Read AGENTS.md, docs/TEAM-PLAN.md and docs/WINTER-FINAL.md. If planning files are missing or fetch fails, never infer release. Continue only safe current-sprint checks. Do not switch or merge over a dirty tree.

## Choose exactly one stage per run

Start locked. Follow the Stage 1 exit gate in docs/WINTER-FINAL.md. Verify the evidence on fetched origin/main, all four sign-offs, the tested SHA, documentation-only marker change and local ancestry. A passing personal test, time of day, local marker or teammate message is insufficient. If any condition is missing, execute only Stage 1 below and STOP after reporting. If already complete, verify and report what remains for the group. Do not start any improvements, even in a separate branch. If the group gate passed before this run and your clean branch contains it, skip Stage 1 implementation and follow Stage 2 only.

## Stage 1 | Current assignment

Inspect what already exists. Finish only missing current work and verify it. Send your Stage 1 evidence to Rohan through your handoff report. Never edit the release marker.

Work only in backend/. Inspect the existing shortage and recommendation routes, models, logic, storage and tests. Preserve valid payloads, response fields, paths and audit action names. Reject blank identifiers, identical source and destination after trimming, invalid quantities, nonpositive capacity and infeasible transfers. Preserve legitimate zero usage and zero lead time. Avoid unrelated refactors.

Use isolated local test storage with no AWS calls. Add automated tests for the worked example below, covered demand, limited surplus, invalid inputs and infeasible transfers. Assert one optimization.recommendation_created event per successful request, no recommendation event for rejection, and unchanged inventory on readback. Ensure fixtures reset between tests. Run the backend suite including existing incident tests. Report changes, test results and any environment limitations. No frontend or documentation work.


Use fictional Medical Kit data. WH-A has 20, minimum 50, usage 10/day for 3 days, demand 30, target 80 and shortage 60. WH-B has 150 and reserves 40. Capacity 45 gives B 105, A 65 and gap 15. Capacity 60 gives B 90, A 80 and gap 0. Reserve 150 makes a transfer infeasible. These are projections. Stored balances stay unchanged.

## Stage 2 | Only after verified group release in a new run

Read the schedule, cuts, shared contract and acceptance table in docs/WINTER-FINAL.md. Confirm the common scope in Rohan’s handoff before implementing optional proposal work. Use local fixtures to avoid waiting on other modules.

Stay in backend/ and infrastructure/ only. Prove real AWS tool execution first and hand Rohan a reproducible command, observed output and storage mode with secrets removed. Test decimal ceiling and zero-use cases. Preserve Stage 1 request and audit contracts. In full scope implement the proposal endpoints exactly as specified with server-side eligibility, recomputed values, idempotency, review transitions, audit records and unchanged stock. Verify readback after browser reload, isolation by incident, stale and invalid cases, and rejection of duplicate reviews. Supply Het example JSON and Rohan API examples in your report. In reduced scope omit proposal routes and focus on correctness, AWS evidence and regression tests. Keep automated tests isolated from AWS.

## End either run

Keep tests and fixtures inside your assigned paths. Do not edit other owners’ files, global styles, dependencies or shared configuration. Never send sample writes to the API. Report the stage, branch, baseline, changed files, actual check results, outstanding integration gaps and next owner. Review git status and diff. Leave changes uncommitted. Do not push, open PRs or merge without explicit authorization.
