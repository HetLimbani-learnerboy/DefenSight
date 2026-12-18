# DefenSight assignment for Anuj

Implement this assignment now in the DefenSight repository. Check git status and the current branch first. Work on my personal branch Anuj with shared baseline bbbca2b (merged PR #3) or a descendant. If my checkout is behind, use a separate clean worktree at that baseline on a fresh codex/anuj-relief branch. Preserve existing changes and report the branch used. Read docs/TEAM-PLAN.md if available. This prompt is self-contained.

Work only in backend/. Inspect the existing shortage and recommendation routes, models, logic, storage and tests. Preserve valid payloads, response fields, paths and audit action names. Reject blank identifiers, identical source and destination after trimming, invalid quantities, nonpositive capacity and infeasible transfers. Preserve legitimate zero usage and zero lead time. Avoid unrelated refactors.

Use isolated local test storage with no AWS calls. Add automated tests for the worked example below, covered demand, limited surplus, invalid inputs and infeasible transfers. Assert one optimization.recommendation_created event per successful request, no recommendation event for rejection, and unchanged inventory on readback. Ensure fixtures reset between tests. Run the backend suite including existing incident tests. Report changes, test results and any environment limitations. No frontend or documentation work.


Use fictional Medical Kit data. WH-A has 20, minimum 50, usage 10/day for 3 days, demand 30, target 80 and shortage 60. WH-B has 150 and reserves 40. Capacity 45 gives B 105, A 65 and gap 15. Capacity 60 gives B 90, A 80 and gap 0. Reserve 150 makes a transfer infeasible. These are projections. Stored balances stay unchanged.

Only implement your assigned portion. Keep tests and fixtures inside your allowed paths. Do not change shared configuration, dependencies or another person's files. If a teammate's work is missing, use local fixtures and continue. Review git status and your diff. Summarize files changed, checks run and any integration gaps. Leave changes uncommitted and do not push or open a PR.
