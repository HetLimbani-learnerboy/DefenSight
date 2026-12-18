# DefenSight assignment for Het

Implement this assignment now in the DefenSight repository. Check git status and the current branch first. Work on my personal branch Het with shared baseline bbbca2b (merged PR #3) or a descendant. If my checkout is behind, use a separate clean worktree at that baseline on a fresh codex/het-relief branch. Preserve existing changes and report the branch used. Read docs/TEAM-PLAN.md if available. This prompt is self-contained.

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

Only implement your assigned portion. Keep tests and fixtures inside your allowed paths. Do not change shared configuration, dependencies or another person's files. If a teammate's work is missing, use local fixtures and continue. Review git status and your diff. Summarize files changed, checks run and any integration gaps. Leave changes uncommitted and do not push or open a PR.
