# DefenSight | Start here

**New to the project?** Read the [standalone project overview](PROJECT-OVERVIEW.md) first. It explains the original problem, solution, design changes, user journey and calculations without requiring the code.

**Current scope** · Winter Hacks, December 2026. DefenSight is the repository name for the original DefenceSphere AI idea. The demo helps a fictional winter relief shelter check whether supplies can last through a delivery delay. It uses public geography and synthetic records. No operational data belongs in this workspace.

## Find the right reference

| Question | Reference |
| --- | --- |
| How do I run it? | [Local setup](../README.md#2-run-locally) and the walkthrough below |
| What does each module do today? | [Implementation map](#implementation-map) |
| What should the six screens look like? | [Design system and 12 screen previews](DESIGN.md) and [offline interactive prototype](wireframes.html) |
| What was proposed and why? | [Product flow, priorities, acceptance case and demo timing](PRODUCT-FLOW.md) |
| Where does DefenSight fall short, and how will we verify the fixes? | [Jury review and Stage 2 solutions](PROJECT-REVIEW.md) |
| What requests can I send? | [API examples](API-EXAMPLES.md), [FastAPI routes](../backend/app/api/routes/) and [request models](../backend/app/models/schemas.py) |
| Where are demo inputs? | [API fixtures](../sample-data/) and [browser sample](../frontend/src/useWorkspace.ts) |
| What should an agent check? | [Contributor and agent guide](../AGENTS.md) |
| Who owns the next sprint? | [Team plan and individual prompts](TEAM-PLAN.md) for [Rohan](prompts/Rohan.md), [Het](prompts/Het.md), [Anuj](prompts/Anuj.md) and [Harsh](prompts/Harsh.md) |
| What does the event require? | [Official Winter Hacks brief](https://www.wemakedevs.org/aws/winter) |

Treat this guide as the current implementation summary. The product plan captures the original scope. The standalone HTML prototype uses separate, temporary data and includes screens ahead of implementation. Open it locally in a browser. GitHub displays the source.

## Implementation map

The simulation opens in Satellite mode. Globe.tsx requests World Terrain (ion asset 1) and Sentinel-2 (3954) independently with the configured token. NASA Blue Marble provides lower-resolution imagery when Sentinel-2 is unavailable. Check the source label after loading.

See [Simulation integrations](SIMULATION.md) for two-depot routing, weather, map layers, exercise presets and the local AWS SAM check. The optional cloud controls are restricted to localhost.

**3D supply simulation** · Open `#simulation` from the sidebar. The lazy-loaded Cesium view in `frontend/src/simulation/` uses fictional WH-B and North shelter data, illustrative geography and constant daily consumption. It works independently of API inventory and never saves a shipment. Play or scrub through three days at 10 kits/day with capacity 45. Expect 60 needed, 10 needed before arrival, 15 total gap and 35 left after filling backorders. Raise capacity to 60 to remove the reserve gap while retaining the early warning. Run `node --test src/simulation/forecast.test.mjs` from frontend with Node 24.

| Destination | Implemented | Remaining work | Code |
| --- | --- | --- | --- |
| Dashboard | API reads, fictional sample fallback, priority incident, kit totals, activity | Live push updates and incident-specific needs | [Dashboard](../frontend/src/Dashboard.tsx), [shell](../frontend/src/App.tsx), [shared components](../frontend/src/components/ui.tsx) |
| Incident intelligence | Cesium, search, marker and register selection, coordinate entry, registration, manual review, revision checks, replay | Full incident editing, attachments, verified geographic boundaries and access control | [Screen](../frontend/src/IncidentIntelligence.tsx), [map](../frontend/src/components/IncidentMap.tsx), [API](../backend/app/api/routes/incidents.py) |
| Equipment & inventory | Item and warehouse filters, comparison, available stock, reserves, deficit, expiry exclusions, equipment lookup and profile, shortage dialog | Stock and equipment entry through UI, QR transactions, maintenance history, batch movement | [Screen](../frontend/src/inventory/index.tsx), [balance rules](../frontend/src/inventory/stock.ts), [tests](../frontend/src/inventory/stock.test.mjs) |
| Predictions | Inventory dialog calls the shortage API. PostgreSQL mode checks saved balances and records calculation history. Maintenance score API uses a heuristic. | Dedicated page, comparisons and validated ML models | [Prediction endpoints](../backend/app/api/routes/predictions.py), [calculations](../backend/app/services/logic.py) |
| Resource optimization | Single-source recommendations explain binding limits and use saved balances in PostgreSQL mode. Separate transfer APIs support approval, dispatch and receipt. | Transfer workflow in the UI | [Recommendation API](../backend/app/api/routes/optimization.py) |
| Reports & audit | Activity feed, summary counts and a CSV export API with S3 storage | Incident-linked recommendation history, handover and export controls in the UI | [ActivityList](../frontend/src/Dashboard.tsx), [store](../backend/app/repositories/store.py) |

## Five-minute walkthrough

1. Start the [seeded API and Vite](../README.md#2-run-locally). Open [Dashboard](http://127.0.0.1:5173/#dashboard). Check the header for the data source. **Try sample** switches to a separate browser-only shelter scenario. **Use API** returns to server records.
2. Open [Incident intelligence](http://127.0.0.1:5173/#incidents). Register a fictional incident or use the map center. Save an assessment under review, then a verified finding. Reload in API mode. The timeline should show registration and both findings. Replay leaves the current decision intact. Older seed records have no registration history.
3. Choose **Check supplies**. The incident title and return link come from the review ID in the URL. Choose the receiving warehouse yourself. This selection is temporary and does not establish a database relationship.
4. In [Equipment & inventory](http://127.0.0.1:5173/#inventory), select Medical Kit and WH-A. Expect 20 usable, 50 minimum, 30 short and 170 spare elsewhere. Select WH-B to see the other warehouses provide 60 spare. Check WH-C for the empty equipment state. Return to WH-A and open the generator profile. The browser sample and API fixtures use different equipment.
5. Select **Estimate shortage**. Enter 10 units per day and 3 days. The target is 80 including reserve, leaving 60 short. Change to 1 day and calculate again for 40 short. In API mode each explicit calculation writes one general audit event. Check [Reports](http://127.0.0.1:5173/#reports). Neither mode moves stock.

### Inventory decisions

- Combine rows by warehouse ID and trimmed, case-insensitive item name. Assume one common unit per item. Sum eligible quantities and use the largest reported minimum once per warehouse and item. This is a demo assumption pending a warehouse-level reserve model.
- An expiry date is usable through that day in India. Missing dates count as undated. Exclude earlier dates and malformed nonempty dates from usable units. Show the next valid expiry. The seed quantities above assume dates before July 2027. Browser fixtures have no expiry.
- Spare stock sums each other warehouse's positive excess over its reserve. Current deficit is the gap to today's minimum. Projected shortage also includes expected use before delivery. Whole-unit inputs avoid fractional rounding in the current API.
- Dashboard kit totals and inventory share the same client calculation. The backend summary counts raw low-stock rows separately. It does not aggregate batches or validate expiry.
- Equipment health is a recorded score. It does not estimate failure probability. Equipment counts never increase consumable stock.

## Decisions and delivery history

| Milestone | Evidence |
| --- | --- |
| Winter relief scope, shared shell and six-screen prototype | [Merged PR #2](https://github.com/HetLimbani-learnerboy/DefenSight/pull/2) · 713d083 |
| Incident Intelligence, manual assessments and timeline | [Merged PR #3](https://github.com/HetLimbani-learnerboy/DefenSight/pull/3) · bbbca2b |
| Equipment, inventory, shortage estimate and project guides | [PR #4](https://github.com/HetLimbani-learnerboy/DefenSight/pull/4) · 144d022 |

The next handoff is a dedicated Predictions flow into transfer review. Reuse the selected incident, warehouse, item, daily use and delay. Pass the **target of 80**, not the shortage of 60, to the recommendation API. For capacity 45, project 15 still missing. Keep actual balances unchanged.

Integration detail for the sprint team: the inventory comparison groups rows by item and warehouse. The team contract uses a single inventory row ID. The seeded case has one matching row per warehouse. If there are multiple batches, resolve the eligible row explicitly before passing a destination ID. Do not submit a second shortage request just to navigate, since each POST writes an audit entry.

The longer-term ideas include delay comparisons, notifications, shift handovers, weather inputs, QR records, maintenance forecasts, imagery review, AI summaries, conversational lookup, offline use and warehouse visualization. These are proposals. The demo prioritizes one complete workflow and transparent calculations. AWS deployment, identity enforcement and model evaluation still need independent verification.
The localhost simulation model selector in Services.tsx appears after Check SAM build. Switching clears the old draft. Only Bedrock briefing invokes a model.

See [Crisis drill](SIMULATION.md#crisis-drill) for the simulation approval flow, convoy timeline and Bedrock comparison.

## Verifying Stage 1

For a live development database, follow the [local RDS startup instructions](../backend/README.md#optional-local-rds-profile). In Vite's `local-rds` development mode, [localIdentity.ts](../frontend/src/localIdentity.ts) supplies the seeded incident officer for registration and assessments and the warehouse manager for estimates and recommendations. The default mode and production build omit these headers. Use fictional records only. After registration and assessment, measure the audit count before calculating the 3-day and 1-day inventory estimates, a 3-day Predictions estimate and recommendations at capacities 45 and 60. Expect five new events and identical inventory. Repeat in sample mode and verify zero writes.

Run the production build and inventory tests from frontend with Node 24. Run `node src/needs/smoke.cjs` with Playwright available, CHROME_PATH pointing to Chrome and TEST_PYTHON pointing to the backend virtual environment. The suite starts a memory API. It checks that editing capacity discards late success responses and changing the source discards late failures. It also checks the 45 and 60 kit proposals, infeasible reserve, audit counts and unchanged balances.

Run `python -m pytest -q` from backend with STORAGE_MODE=memory. For all three PostgreSQL checks, set TEST_DATABASE_URL to a disposable PostGIS database with "test" in its name and DATABASE_URL to a different database URL for the isolation check. Never use shared records as test fixtures. The transfer service flushes new events before reading their timestamps. In the partial receipt example, 45 delivered kits include 5 damaged kits. The destination goes from 20 to 60 usable kits and stays at 60 after rejection of another request.
