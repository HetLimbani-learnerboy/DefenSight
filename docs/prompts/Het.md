# DefenSight assignment for Het

Work on the exact personal branch Het in your own DefenSight checkout. Check git status -sb, fetch origin and inspect existing changes first. Preserve all in-progress work. Read AGENTS.md, docs/TEAM-PLAN.md and docs/WINTER-FINAL.md. If planning files are missing or fetch fails, never infer release. Continue only safe current-sprint checks. Do not switch or merge over a dirty tree.

## Choose exactly one stage per run

Start locked. Follow the Stage 1 exit gate in docs/WINTER-FINAL.md. Verify the evidence on fetched origin/main, all four sign-offs, the tested SHA, documentation-only marker change and local ancestry. A passing personal test, time of day, local marker or teammate message is insufficient. If any condition is missing, execute only Stage 1 below and STOP after reporting. If already complete, verify and report what remains for the group. Do not start any improvements, even in a separate branch. If the group gate passed before this run and your clean branch contains it, skip Stage 1 implementation and follow Stage 2 only.

## Stage 1 | Current assignment

Inspect what already exists. Finish only missing current work and verify it. Send your Stage 1 evidence to Rohan through your handoff report. Never edit the release marker.

Work exclusively in frontend/src/optimization/. Export the default React component from index.tsx using the optimization contract below and import InventoryItem from ../types. Build a standalone preview with fixture IDs and scoped styles. Do not touch routing, shared types, api.ts or global CSS.

Resolve the destination by row ID. Offer only other warehouses holding the same item. Display source stock and reserve, validate positive integer capacity and submit through a local typed client using VITE_API_BASE_URL and POST /api/optimization/recommend. Map destination_required to target, not shortage. Use existing TransferRequest fields and response keys in backend/app/api/routes/optimization.py. Show suggested quantity, both projected balances, remaining gap, limiting constraint, human approval requirement and View activity. Never change stock. Clear stale proposals on edits or failure. Handle missing rows, no sources, loading, 422 and retry.

Use mocked responses to exercise the three capacity/reserve cases below without the backend or Rohan’s shell. Verify the preview at mobile and desktop sizes and report results.

Keep sample data local. Pass demo=true for sample or offline inventory and previews. Only POST live records on explicit submission because both calls create audit events. In demo mode use local fixtures and label projections as simulated.

Het exports frontend/src/optimization/index.tsx with default component props
```ts
{
  demo: boolean
  incidentId: string
  inventory: InventoryItem[]
  destinationId: string
  target: number
  onViewActivity: () => void
}
```

Use fictional Medical Kit data. WH-A has 20, minimum 50, usage 10/day for 3 days, demand 30, target 80 and shortage 60. WH-B has 150 and reserves 40. Capacity 45 gives B 105, A 65 and gap 15. Capacity 60 gives B 90, A 80 and gap 0. Reserve 150 makes a transfer infeasible. These are projections. Stored balances stay unchanged.

## Stage 2 | Only after verified group release in a new run

Read the schedule, cuts, shared contract and acceptance table in docs/WINTER-FINAL.md. Confirm the common scope in Rohan’s handoff before implementing optional proposal work. Use local fixtures to avoid waiting on other modules.

Stay exclusively in frontend/src/optimization/. Keep Stage 1 props and add only the optional scenario prop in the plan. Rank all eligible sources locally, show why an option wins and let the user override it. Test ties, exclusions, reserve, capacity, missing rows, stale edits and unchanged stock. In full scope build the typed proposal client and explicit Save, reload by incident and review controls, with mock fixtures matching Anuj’s exact JSON. Handle duplicate clicks, lost responses, conflicts and retry. Test 390 and 1440 px. In reduced scope keep the working recommendation and activity flow and omit all new save/review controls. Hand Rohan recorded figures and integration requirements.

## End either run

Keep tests and fixtures inside your assigned paths. Do not edit other owners’ files, global styles, dependencies or shared configuration. Never send sample writes to the API. Report the stage, branch, baseline, changed files, actual check results, outstanding integration gaps and next owner. Review git status and diff. Leave changes uncommitted. Do not push, open PRs or merge without explicit authorization.
