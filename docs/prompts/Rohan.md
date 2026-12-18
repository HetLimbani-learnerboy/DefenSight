# DefenSight assignment for Rohan

Implement this assignment now in the DefenSight repository. Check git status and the current branch first. Work on my personal branch Rohan with shared baseline bbbca2b (merged PR #3) or a descendant. If my checkout is behind, use a separate clean worktree at that baseline on a fresh codex/rohan-relief branch. Preserve existing changes and report the branch used. Read docs/TEAM-PLAN.md if available. This prompt is self-contained.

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

Only implement your assigned portion. Keep tests and fixtures inside your allowed paths. Do not change shared configuration, dependencies or another person's files. If a teammate's work is missing, use local fixtures and continue. Review git status and your diff. Summarize files changed, checks run and any integration gaps. Leave changes uncommitted and do not push or open a PR.
