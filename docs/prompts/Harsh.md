# DefenSight assignment for Harsh

Work on the exact personal branch Harsh in your own DefenSight checkout. Check git status -sb, fetch origin and inspect existing changes first. Preserve all in-progress work. Read AGENTS.md, docs/TEAM-PLAN.md and docs/WINTER-FINAL.md. If planning files are missing or fetch fails, never infer release. Continue only safe current-sprint checks. Do not switch or merge over a dirty tree.

## Choose exactly one stage per run

Start locked. Follow the Stage 1 exit gate in docs/WINTER-FINAL.md. Verify the evidence on fetched origin/main, all four sign-offs, the tested SHA, documentation-only marker change and local ancestry. A passing personal test, time of day, local marker or teammate message is insufficient. If any condition is missing, execute only Stage 1 below and STOP after reporting. If already complete, verify and report what remains for the group. Do not start any improvements, even in a separate branch. If the group gate passed before this run and your clean branch contains it, skip Stage 1 implementation and follow Stage 2 only.

## Stage 1 | Current assignment

Inspect what already exists. Finish only missing current work and verify it. Send your Stage 1 evidence to Rohan through your handoff report. Never edit the release marker.

Work only in frontend/src/needs-form/. Create a small React and TypeScript form in index.tsx with a default export using the exact form contract below. Use local scoped CSS and native controls. Populate warehouse and item dropdowns from rows. Reset an invalid item when warehouse changes. Validate nonnegative finite daily usage and whole nonnegative delay days. Call onChange on edits and onEstimate with the selected inventory row ID and numbers on valid submission. Show target and shortage, a covered message for zero and no old result after edits. Include labels, keyboard operation and an empty inventory state.

Create a tiny standalone Vite HTML and TSX preview in your folder with mock callbacks, two sample rows with IDs and examples for shortage 60 and covered 0. Import only React, ReactDOM and local files. Check the preview and invalid inputs. Skip the full app build, Cesium, backend, Docker and AWS. No documentation or API work.

Harsh exports frontend/src/needs-form/index.tsx with default component props
```ts
{
  rows: { id: string, warehouse_id: string, item_name: string }[]
  onChange: () => void
  onEstimate: (rowId: string, dailyUse: number, days: number) => void
  result: { target: number, shortage: number } | null
}
```


Use fictional Medical Kit data. WH-A has 20, minimum 50, usage 10/day for 3 days, demand 30, target 80 and shortage 60. WH-B has 150 and reserves 40. Capacity 45 gives B 105, A 65 and gap 15. Capacity 60 gives B 90, A 80 and gap 0. Reserve 150 makes a transfer infeasible. These are projections. Stored balances stay unchanged.

## Stage 2 | Only after verified group release in a new run

Read the schedule, cuts, shared contract and acceptance table in docs/WINTER-FINAL.md. Confirm the common scope in Rohan’s handoff before implementing optional proposal work. Use local fixtures to avoid waiting on other modules.

Stay exclusively in frontend/src/needs-form/. Preserve your existing public props. Add an accessible fictional fog toggle for two extra days. Keep base and effective days visible, include the previous submitted delay, invalidate on edits and pass effective days only on explicit valid Estimate. Avoid accumulating days. Rohan owns the resulting forecast math. Test 3 → 5 → 3, zero, invalid input, empty rows, keyboard operation and narrow screens in the standalone preview. Provide Rohan the exact interaction sequence and any legibility issues. No API, shared types, docs or full application changes.

## End either run

Keep tests and fixtures inside your assigned paths. Do not edit other owners’ files, global styles, dependencies or shared configuration. Never send sample writes to the API. Report the stage, branch, baseline, changed files, actual check results, outstanding integration gaps and next owner. Review git status and diff. Leave changes uncommitted. Do not push, open PRs or merge without explicit authorization.
