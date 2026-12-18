# Predictions walkthrough

Use fictional records only. Start the frontend and API using the [local setup](../../README.md). For the recording, choose **Try sample** or use the automatic offline scenario.

| Step | Expected observation |
| --- | --- |
| Open Incidents, select Cold wave at North shelter and choose Estimate needs. | Predictions keeps the saved incident selected even if the map is unavailable. |
| Select WH-A Medical Kit. Enter 10 per day and 3 days. Choose Estimate shortage. | Demand 30 plus minimum 50 gives target 80. With 20 recorded, shortage is 60. |
| Preview with WH-B reserve 40 and capacity 45. | Offer 45. Projected B 105, A 65. Remaining gap 15. |
| Change capacity to 60. Preview again. | Previous result disappears on edit. Offer 60. Projected B 90, A 80. Gap 0. |
| Set reserve to 150 and preview. | No feasible transfer. No previous offer remains. |
| View recent activity, then check Inventory. | Activity is workspace-wide. Local previews create no entries. Recorded A 20 and B 150 are unchanged. |
| Estimate for WH-B with the same usage. | Target 70. No replenishment or transfer controls. |
| Switch incidents or edit usage during an estimate. | Old results disappear and delayed replies cannot restore them. |

## API and failure checks

Use a fresh local memory backend. Check empty incidents, then register a fictional incident and check empty inventory. Add the two kit rows above through the inventory API. Refresh, select the incident and repeat the estimate. Check Reports for **prediction shortage**. The audit action identifies the item. It does not establish an incident link.

Fail only the inventory read and verify Retry fetches current records before estimation. Fail the estimate, then submit again. Disconnect all reads and verify sample mode issues no POST. At 390 and 1440 pixels, check keyboard access, readable gap and no horizontal scrolling. Ask a teammate to locate the 15-kit gap without prompting before recording.

## Implementation and automated check

[Incident action](../../frontend/src/IncidentIntelligence.tsx) → [hash routes and activity refresh](../../frontend/src/App.tsx) → [Predictions](../../frontend/src/needs/index.tsx). The screen uses the existing workspace reads and shortage client. [Adapter](../../frontend/src/needs/adapter.tsx) holds both temporary components. Replace its exports with the default components from ../needs-form and ../optimization once available. Recheck the three scenarios and confirm an explicit API recommendation creates an activity entry without moving stock. The current preview uses the first matching alternate warehouse.

From frontend run `npm run build`, then `node src/needs/smoke.cjs` with Playwright available to Node, CHROME_PATH pointing to Chrome and TEST_PYTHON pointing to the backend virtual environment's Python. The test starts a temporary memory API, intercepts failure cases and blocks external assets.

No AWS persistence, approval, dispatch or delivery is demonstrated. Only show AWS evidence after verifying the same record survives a restart and removing account details and secrets.
