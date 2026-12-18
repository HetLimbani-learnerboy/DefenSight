# DefenSight | Winter Hacks product flow

> Historical planning baseline. See [Start here](START-HERE.md) for current implementation status, test steps and merged work. The table below describes the original starter.

Proposed team baseline for December 17–20, 2026. DefenSight is the repository name for the DefenceSphere AI concept. This is a source review at 4a32dd7. Runtime behavior and AWS deployment remain unverified.

## The decision we help someone make

A cold wave delays deliveries to a fictional relief shelter. The incident officer records the disruption. A logistics officer needs to know how many medical kits the shelter will lack before the next delivery, what another warehouse can spare and what will still be missing. All locations used for incident reports, needs and stock are simulated. Public map imagery provides context only.

**Demo success** means a first-time user can explain the suggested quantity, identify the remaining gap and find the recorded recommendation without opening API docs. The full product continues through authorized approval and confirmed receipt.

The [Winter Hacks brief and judging criteria](https://www.wemakedevs.org/aws/winter) emphasize seasonal impact, AWS use, usability, working execution and the recorded demo. Build during the event. Use an AWS service or AWS open-source project for prize eligibility. Local builds are eligible for judging. Submit the repo, write-up and video under three minutes by the December 20 midnight IST cutoff. Complete student verification.

## What exists and what to build

| Capability | Evidence in the repository | Next useful increment |
| --- | --- | --- |
| Dashboard | [App.tsx](../frontend/src/App.tsx) loads counts, equipment, incidents and a map. All five other destinations share a placeholder. One failed request blocks the whole refresh. | Make open assessments actionable. Load panels independently and hide unfinished links in the demo. |
| Incident assessment | [Cesium viewer](../frontend/src/components/IncidentMap.tsx) plots markers on an ellipsoid. API supports list, create and detail. Timeline is disabled. | Connect form, list and marker to one selected incident. Add recorded assessment history later. |
| Equipment and inventory | [Schemas](../backend/app/models/schemas.py) cover health, condition, warehouse, quantity, minimum and expiry. List and create APIs exist. | Compare stock for one item across warehouses. Show condition separately from available consumables. |
| Maintenance and shortage | [Service logic](../backend/app/services/logic.py) uses health and hours for a risk heuristic and daily use times lead time for demand. | Label estimates as rule-based. Show inputs and assumptions. Reserve ML claims for a trained model evaluated on held-out data. |
| Resource allocation | [Recommendation route](../backend/app/api/routes/optimization.py) caps a single transfer by reserve, gap and capacity. It logs the suggestion. | Explain the limiting factor and unmet demand. No multi-source solver, approval or stock movement exists yet. |
| Reports and audit | Summary counts and audit reads exist. Recommendation events identify the item, which can recur across incidents. | Show the returned plan and recent activity separately. Add linked IDs before claiming incident-specific history. |
| Access and cloud | [SAM template](../infrastructure/template.yaml) and [storage adapter](../backend/app/repositories/store.py) provide an AWS starting point. | Verify a real AWS-backed write and read. Treat role labels as illustrative until server authorization works. |

## Primary path and screen behavior

Use the [six-module navigation and design system](DESIGN.md). Predictions and Resource optimization have dedicated screens that retain the selected incident. Activity lives in Reports & audit.

| Step | What the user sees and does | Data and exit condition |
| --- | --- | --- |
| 1. Overview | Open a pending assessment or choose **Report incident**. Show demo mode, storage mode and last successful refresh. | GET /api/reports/summary and /api/incidents. Missing counts display “Unavailable”. |
| 2. Incident | Enter title, category, description, severity and location. Offer a fictional cold-wave preset. Select **Save and assess**. | POST /api/incidents. On success select the returned ID, focus the marker and highlight the matching row. Preserve input on validation errors. |
| 3. Needs | Choose the receiving warehouse and item. Enter kits used per day and delayed delivery time. Select **Estimate shortage**. | GET /api/inventory then POST /api/predictions/shortage. If covered, show the margin and stop. |
| 4. Review | Choose a different source holding the same item, show its reserve and enter capacity. Select **Generate plan**. | POST /api/optimization/recommend. Show projected balances, constraint and remaining gap. A feasibility error offers a different source or capacity. |
| 5. Activity | Show **Recommendation recorded · stock unchanged** and **View activity**. | GET /api/audit. Show time, action and item. If activity fails, retry the read without generating another plan. |

The incident schema has no warehouse or item link. For the first demo keep incident ID, receiving warehouse, item and inputs together in temporary UI state. Label unsaved inputs and clear them on incident change. For durable handoff add a need record with incident ID, warehouse ID, item ID, daily use, lead time and author. Reference its ID from the recommendation and audit event.

### Worked acceptance test

Use [sample inventory](../sample-data/inventory.json) and a new fictional cold-wave incident. Daily use and delivery delays below are scenario inputs.

| Measure | Expected result |
| --- | --- |
| WH-A has 20 kits, minimum 50, uses 10/day, delivery in 3 days | Demand 30, target 80, shortage 60 |
| WH-B has 150 kits and must retain 40 | Surplus 110 |
| Capacity 45 | Suggest 45. Projected WH-B 105, WH-A 65. Still short 15 against the target. |
| Change capacity to 60 | Suggest 60. Projected WH-B 90, WH-A 80. Gap closed. Stored balances remain 150 and 20. |
| Change WH-B reserve to 150 | No feasible transfer. Remove any previous suggestion. |

Pass **80** as destination_required. Sending the shortage of 60 would subtract WH-A stock twice. The dashboard's low-stock flag checks the minimum only. A warehouse can be above minimum today and still face a projected shortage. Use whole kits per day for this demo because the current service truncates fractional gaps.

### Rendering and usability checks for Rohan

- Desktop layout pairs a selectable incident list with the map and a details panel. On phones show the list first, then details with an optional map. Keep the primary action reachable without horizontal scrolling.
- Use one selected ID for row, marker and panel. Keep the viewer mounted across selection changes. Offer coordinates and list navigation if WebGL or tiles fail.
- Pair severity colors with text. Keep “Under review” distinct from “Verified” and projected stock distinct from recorded stock. Support keyboard selection and restore focus when a panel closes.
- Show loading, empty, stale and retry states per panel. Disable duplicate submissions. Invalidate the plan when inputs change. Both calculation endpoints write audit events, so submit explicitly instead of on every keystroke.
- Test at 390 px and 1440 px, with keyboard only, with the map unavailable and with a failed API read. Ask a teammate to find the remaining 15 kits without coaching. If they miss it, move the gap above the chart.

## Feature priorities

| Priority | Addition | Why it earns the effort |
| --- | --- | --- |
| First | Incident-to-plan path above, including activity and map fallback | Delivers one demonstrable outcome using existing routes. |
| First | Winter delay comparison | Compare normal one-day delivery with three days. The shortage grows from 40 to 60 kits. Show the extra 20 as a scenario estimate. |
| Next | Approval, rejection and receipt | Gives logistics officers accountable handoff. Requires backend work described below. |
| Next | Shift handover summary | Show incident, assumptions, unresolved gap, owner and next review time. Requires saved needs and linked history. |
| Next | Assessment timeline and equipment QR lookup | Replay actual timestamped updates and open an authorized equipment profile by ID. Avoid fabricated history. |
| Later | Batch expiry, earliest-expiry selection, inspection reminders and check-in/out | Requires batch and equipment movement history. |
| Later | Validated maintenance model, consumption forecasts and multi-warehouse optimization | Compare against current baselines and test reserve and capacity constraints before presenting improvements. |
| Later | Building layers, imagery comparison and damage observations | Require suitable imagery, provenance and validation. Keep manual assessments visibly separate. |

### Completion rules for the full product

Incident officers record assessments. Maintenance officers update equipment history. Logistics officers review proposals and confirm receipt. Administrators manage access. Enforce permissions on the server.

Proposed → Approved → Completed, or Proposed → Rejected with reason. Approval leaves balances unchanged. On completion recheck stock and reserves, reject stale plans, update both balances and record the audit event atomically. Repeating completion must leave balances unchanged. Record actor, timestamp, incident, transfer and before/after quantities. A completed transfer does not automatically verify an incident.

## Build order and submission

1. Agree on the sample calculation and response fields. Extend [the API client](../frontend/src/api.ts) with typed shortage and recommendation calls. Connect the incident form and inventory selection.
2. Render the comparison, review and activity screens. Run the worked test before adding secondary features.
3. Use the existing DynamoDB path for the demo if available. The concept also proposes PostgreSQL. Keep one storage path for this sprint. Verify the same record survives a backend restart and capture AWS evidence without secrets. Describe only the integration actually exercised.
4. Record 2 minutes 45 seconds. Spend 20 seconds on the shelter problem, 35 on registration and the map, 35 on delayed demand, 40 on the partial plan and revised capacity, 25 on activity and AWS evidence, and 10 on the remaining human decision.

## Branch workflow

At review time the personal branch is Rohan and the shared default is main. Use the exact remote spelling. Before work and after merged PRs, check the working tree, commit intended changes on Rohan, then run the following from a clean tree.

```powershell
git switch Rohan
git fetch origin
git merge --ff-only origin/Rohan
git merge origin/main
git status
```

If the personal branch has diverged, inspect both histories and reconcile them on Rohan before merging the default branch. For conflicts, review both changes, stage resolved files individually and finish the merge. Recheck the frontend build and affected flows after integration. Push only to origin Rohan when requested. Updating the shared branch requires the leader's explicit direction.
