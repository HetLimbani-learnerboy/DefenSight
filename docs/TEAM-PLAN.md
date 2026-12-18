# DefenSight | Four-person sprint

**Stage 1 is active. Stage 2 is locked.** Finish the entire current sprint below before anyone begins the [Winter Hacks improvement plan](WINTER-FINAL.md). Use the updated individual prompts even if your part is already merged. Early finishers verify Stage 1 and stop. A time slot, individual sign-off or merged component alone never unlocks improvements.

Deliver one working path from a saved incident to a shortage estimate, a proposed transfer and an activity entry. Use the [worked example](PRODUCT-FLOW.md#worked-acceptance-test). Approval and stock movement are outside this sprint.

## Start independently

Use a clean personal checkout containing the latest fetched `origin/main` and these planning files. Preserve in-progress work. Each person copies their entire linked prompt into Codex. Read the [release gate and schedule](WINTER-FINAL.md) first. Keep each review limited to the assigned paths.

| Person | Copy-ready prompt | Estimated share |
| --- | --- | ---: |
| Rohan | [Open prompt](prompts/Rohan.md) | 30% |
| Het | [Open prompt](prompts/Het.md) | 30% |
| Anuj | [Open prompt](prompts/Anuj.md) | 30% |
| Harsh | [Open prompt](prompts/Harsh.md) | 10% |

Effort estimates assume Harsh has about one third of the time available to each other person. Each point represents one similar block of focused work. Integration is included in Rohan's budget.

| Owner | Points | Exclusive files and deliverables |
| --- | ---: | --- |
| Rohan | 9 | Own docs/demo/ and frontend/src/{App.tsx, IncidentIntelligence.tsx, api.ts, types.ts, useWorkspace.ts, needs/}. Carry the selected incident into Predictions (2), connect inventory and shortage requests (1), wire screens and run the combined smoke test (3). Write the manual checklist, draft the 2m45s demo script and review wording for simulated data, projections and human approval (3). |
| Het | 9 | Own frontend/src/optimization/ only. Build the source picker and capacity controls (3), local recommendation client and projected balances with remaining gap (3), standalone preview and tests for retries, failure and stale results (3). |
| Anuj | 9 | Own backend/ only. Validate shortage and recommendation inputs including distinct warehouses and positive capacity (3), verify the proposal records one audit entry without changing stock and handle errors (3), automate the worked cases and audit readback in backend/tests/ (3). Preserve existing valid requests and responses. |
| Harsh | 3 | Own frontend/src/needs-form/ only. Build warehouse and item dropdowns (1), daily usage and delay fields with simple validation (1), and a shortage or covered result panel with scoped CSS (1). Use fixed examples in a small standalone preview. No documentation, API calls or full app build. |

## Agreements that remove waiting

- Rohan and Het use the current API route definitions as the contract. Each keeps mock responses, tests and scoped CSS inside their own feature folder. No shared stylesheet, dependency or configuration edits. Anuj uses local test data and the existing API without waiting for a UI.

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

Use inventory row IDs for rowId and destinationId. Add fixture IDs locally when sample JSON omits them. For a positive shortage the target is destination quantity plus recommended replenishment. Pass 80 as destination_required in the worked example.

Rohan owns integration and temporary stand-ins under needs/. Harsh calls onChange when inputs change so Rohan can invalidate stale responses. Het and Harsh each mount isolated previews. Anuj uses isolated local storage. All four can finish their own checks without another branch. Once both components are available Rohan replaces stand-ins, runs the combined walkthrough and confirms that Reports shows recent activity. Each owner fixes their own files.

## Independent checks

| Scenario | Expected outcome |
| --- | --- |
| WH-A has 20, minimum 50, daily use 10 for 3 days | Demand 30, target 80, shortage 60 |
| WH-B has 150, reserve 40, capacity 45 | Offer 45, projected B 105 and A 65, gap 15 |
| Raise capacity to 60 | Offer 60, projected B 90 and A 80, gap zero |
| Raise reserve to 150 | No feasible plan, clear prior suggestion |
| Read stock after either successful proposal | B 150 and A 20, recommendation visible in recent activity |

Only after the team confirms reassignment, if Harsh is unavailable, split needs-form/ into three separately owned files. Rohan takes index.tsx and the dropdowns, Het takes UsageFields.tsx and Anuj takes Result.tsx. Rohan keeps all documentation. Each then has 10 points.
