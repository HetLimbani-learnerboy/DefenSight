# Predictions walkthrough

Use fictional records only. Start the frontend and API using the [local setup](../../README.md). For the recording, choose **Try sample** or use the automatic offline scenario.

| Step | Expected observation |
| --- | --- |
| Open Incidents, select Cold wave at North shelter and choose Estimate needs. | Predictions keeps the saved incident selected even if the map is unavailable. |
| Select WH-A Medical Kit. Enter 10 per day and 3 days. Choose Estimate shortage. | Demand 30 plus minimum 50 gives target 80. With 20 recorded, shortage is 60. |
| Select WH-B (recorded reserve 40), enter capacity 45 and choose Get recommendation. | Offer 45. Projected B 105, A 65. Remaining gap 15. |
| Change capacity to 60. Get another recommendation. | Previous result disappears on edit. Offer 60. Projected B 90, A 80. Gap 0. |
| Choose View activity after a successful recommendation, then check Inventory. | Activity is workspace-wide. Local previews create no entries. Recorded A 20 and B 150 are unchanged. |
| Estimate for WH-B with the same usage. | Target 70. No replenishment or transfer controls. |
| Switch incidents or edit usage during an estimate. | Old results disappear and delayed replies cannot restore them. |

## API and failure checks

Use a fresh local memory backend. Check empty incidents, then register a fictional incident and check empty inventory. Add the two kit rows above through the inventory API. Refresh, select the incident and repeat the estimate. Request a recommendation and choose View activity. Check Reports for **prediction shortage** and **optimization recommendation created**. Each successful submission adds one event. Verify both balances by reading inventory again. In a separate fixture set WH-B minimum to 150 and request another recommendation. Expect HTTP 422, no proposal and no new recommendation event. The audit action identifies the item. It does not establish an incident link.

Fail only the inventory read and verify Retry fetches current records before estimation. Fail the estimate, then submit again. Disconnect all reads and verify sample mode issues no POST. At 390 and 1440 pixels, check keyboard access, readable gap and no horizontal scrolling. Ask a teammate to locate the 15-kit gap without prompting before recording.

## Implementation and automated check

[Incident action](../../frontend/src/IncidentIntelligence.tsx) → [hash routes and activity refresh](../../frontend/src/App.tsx) → [Predictions](../../frontend/src/needs/index.tsx). The screen uses the existing workspace reads and shortage client. The [adapter](../../frontend/src/needs/adapter.tsx) imports the [form](../../frontend/src/needs-form/index.tsx) and [recommendation component](../../frontend/src/optimization/index.tsx). A fractional target displays the estimate and a whole-unit message because the transfer endpoint accepts integer targets.

From frontend run `npm run build`, then `node src/needs/smoke.cjs` with Playwright available to Node, CHROME_PATH pointing to Chrome and TEST_PYTHON pointing to the backend virtual environment's Python. The test starts a temporary memory API, intercepts failure cases and blocks external assets.

No AWS persistence, approval, dispatch or delivery is demonstrated. Only show AWS evidence after verifying the same record survives a restart and removing account details and secrets.

## Pending verification before sign-off

Delay the recommendation response for capacity 45. Change capacity to 60 before the response arrives. The old proposal must stay hidden until a new submission succeeds. The merged optimization component at b021a72 displayed the late response during integration testing. Het owns this fix. The browser test checks this case and reports the failure after completing the other checks.

After the fix and integration reach main, repeat the walkthrough and test suites on the same clean commit. Record each owner's confirmation against the reviewed revision before preparing release evidence.
