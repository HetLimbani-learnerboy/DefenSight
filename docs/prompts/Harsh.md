# DefenSight assignment for Harsh

Implement this assignment now in the DefenSight repository. Check git status and the current branch first. Work on my personal branch Harsh with shared baseline bbbca2b (merged PR #3) or a descendant. If my checkout is behind, use a separate clean worktree at that baseline on a fresh codex/harsh-relief branch. Preserve existing changes and report the branch used. Read docs/TEAM-PLAN.md if available. This prompt is self-contained.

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

Only implement your assigned portion. Keep tests and fixtures inside your allowed paths. Do not change shared configuration, dependencies or another person's files. If a teammate's work is missing, use local fixtures and continue. Review git status and your diff. Summarize files changed, checks run and any integration gaps. Leave changes uncommitted and do not push or open a PR.
