# DefenSight assignment for Rohan

Work on the exact personal branch Rohan in your own DefenSight checkout. Check git status -sb, fetch origin and inspect existing changes first. Preserve all in-progress work. Read AGENTS.md, docs/TEAM-PLAN.md and docs/WINTER-FINAL.md. If planning files are missing or fetch fails, never infer release. Continue only safe current-sprint checks. Do not switch or merge over a dirty tree.

## Choose exactly one stage per run

Start locked. Follow the Stage 1 exit gate in docs/WINTER-FINAL.md. Verify the evidence on fetched origin/main, all four sign-offs, the tested SHA, documentation-only marker change and local ancestry. A passing personal test, time of day, local marker or teammate message is insufficient. If any condition is missing, execute only Stage 1 below and STOP after reporting. If already complete, verify and report what remains for the group. Do not start any improvements, even in a separate branch. If the group gate passed before this run and your clean branch contains it, skip Stage 1 implementation and follow Stage 2 only.

## Stage 1 | Current assignment

Inspect what already exists. Finish only missing current work and verify it. After authorized merges replace both stand-ins with the real components. You alone may prepare docs/demo/stage-1-pass.md following the plan, only after all four confirmations and successful checks on one integrated main SHA. Never pre-create the file. Stop after the handoff.

Own docs/demo/ and only these frontend/src paths: App.tsx, IncidentIntelligence.tsx, api.ts, types.ts, useWorkspace.ts and needs/. Preserve any inventory work already present.

Carry a saved incident into Predictions. Load inventory, resolve the selected row by ID and call POST /api/predictions/shortage using its item_name, current_stock from quantity, minimum_stock, average_daily_use and lead_time_days. Map recommended_replenishment to shortage. For positive shortage pass quantity + shortage as target to optimization. For covered stock show the target from minimum plus demand and stop. Clear results on edits or incident changes, ignore stale responses and handle loading, errors and retry. Open Reports for recent activity without claiming incident-specific filtering.

Use the two component contracts below. If either component is absent, use a typed local stand-in inside needs/ with the worked example. Never create files in teammates’ folders or import missing modules. Keep integration in one adapter. Replace stand-ins when available and report any remaining swaps. Test all states with fixtures, run the frontend build and distinguish simulated checks from live checks.

Write docs/demo/checklist.md with steps and expected numbers and docs/demo/script.md with a 165-second timed walkthrough following docs/PRODUCT-FLOW.md. Review claims about projections, human approval, simulated data and AWS evidence. Only describe verified behavior as working.

Harsh exports frontend/src/needs-form/index.tsx with default component props
```ts
{
  rows: { id: string, warehouse_id: string, item_name: string }[]
  onChange: () => void
  onEstimate: (rowId: string, dailyUse: number, days: number) => void
  result: { target: number, shortage: number } | null
}
```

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

Own the integration and evidence. Keep your existing paths and add only README.md, docs/START-HERE.md and docs/API-EXAMPLES.md. Link the saved incident to an explicitly chosen row in session state. Reuse inventory eligibility rules. Implement the forecast, prior successful scenario comparison, decimal rounding and zero-use behavior in needs/. Pass effective inputs to Het via the optional scenario prop. Exercise Harsh’s toggle and Het’s selection against the actual API. Guard stale results and sample isolation. Run full acceptance at both widths, observe an unfamiliar user if available, reconcile the implementation map and examples with shipped behavior and prepare the 165-second script, recording checklist and submission writeup. Own scope cuts and final verification. Obtain evidence from Anuj before making AWS claims. Do not publish or submit without authorization.

## End either run

Keep tests and fixtures inside your assigned paths. Do not edit other owners’ files, global styles, dependencies or shared configuration. Never send sample writes to the API. Report the stage, branch, baseline, changed files, actual check results, outstanding integration gaps and next owner. Review git status and diff. Leave changes uncommitted. Do not push, open PRs or merge without explicit authorization.
