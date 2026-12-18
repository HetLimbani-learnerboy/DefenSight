# DefenSight

**From an incident report to a supply decision**  
Project overview · Winter Hacks · December 2026 · Implementation snapshot after PR #4

A cold wave delays deliveries to a shelter. Its storeroom holds 20 medical kits. The shelter wants to keep 50 in reserve and expects to use 10 a day. If the next delivery takes three days, **how many more kits should the coordinator request?**

DefenSight brings the incident report, location, equipment condition and warehouse balances into one workspace. In this case, it shows why the shelter needs **60 more kits**, even though today's stock count is only 30 below minimum. It also lets a coordinator see where spare stock exists. The longer-term goal is to follow a proposed transfer through human approval, delivery and reconciliation.

This guide explains the original **DefenceSphere AI** proposal, how it became **DefenSight**, and what a person can actually do in the application. All examples are fictional. The software is a hackathon demonstration, with no connection to operational defence or emergency systems.

**Reading guide** · [Problem](#problem-statement) · [Original idea](#original-project-idea) · [Solution](#proposed-solution) · [Changes](#how-the-project-evolved) · [Features](#feature-list) · [Journey](#user-journey) · [Calculations](#worked-example) · [Architecture](#how-the-system-works) · [Roadmap](#remaining-work)

## Problem statement

An incident officer can know that a road is blocked while a warehouse manager knows how many kits are on a shelf. Neither fact by itself tells a coordinator whether the shelter can meet demand until the next delivery. That decision also depends on how current the report is, which supplies are usable, which equipment needs attention and what other warehouses can spare.

| Decision | What can go wrong when records are separate |
| --- | --- |
| Is the incident still affecting access? | A preliminary report can be mistaken for a verified inspection, or an older update can obscure a newer one. |
| What can the site use today? | A stock count can include expired goods. A listed generator may be waiting for maintenance. |
| How much will be needed? | Comparing today's balance with the minimum ignores consumption during the delay. |
| Who could supply the difference? | Moving the entire shortage from one warehouse might breach its reserve or exceed vehicle capacity. |
| Who made the decision and what happened? | A recommendation can be mistaken for a completed delivery, leaving the next shift with an incorrect balance. |

**The design challenge** is to give each person enough evidence to make the next decision, preserve the assumptions behind it and distinguish what was reported, calculated, approved and physically received.

## Original project idea

The original proposal, **DefenceSphere AI — AI-Powered Defence Incident Intelligence & Logistics Management System**, was a decision-support platform for authorized defence administrators and emergency-response teams. The central idea was to connect four capabilities around one incident record.

### 1. Understand the incident in 3D

An officer searches for a location, registers an incident and examines nearby roads, buildings or other infrastructure on a 3D map. Each asset would have its own inspection status, observations, evidence and timestamp. Officers could compare before-and-after imagery and replay changes over time. Any automated observation would be clearly labeled and subject to manual verification. Building-level claims would require suitable imagery and a validated method.

### 2. Understand equipment and inventory

The proposal separates **equipment**, which is tracked individually, from **supplies**, which are counted in units. A generator has a serial number, condition, inspection history and current warehouse. Medical kits have quantities, batch dates, expiry dates and a minimum reserve. A QR code would open an authorized equipment profile by ID and support check-in and check-out. For perishable stock, the system would recommend using eligible batches that expire first.

### 3. Anticipate failures and shortages

Maintenance teams would use operating hours, inspections, sensor readings and repair history to prioritize equipment for attention. Logistics teams would use consumption history and expected delivery times to estimate demand. Each result would explain its main inputs and uncertainty.

The proposed research path started with public industrial maintenance data such as AI4I 2020, with NASA C-MAPSS as a possible later experiment for remaining useful life. The team considered moving averages, random forests, XGBoost and feature explanations using SHAP. These were candidate methods. Industrial test data does not establish performance on defence equipment.

### 4. Recommend resource transfers

The proposed optimizer would compare several warehouses and minimize a combination of transport cost, unmet demand and expiry waste. It would enforce stock availability, minimum reserves, destination limits and transport capacity. Google OR-Tools was proposed for this constrained allocation problem. A logistics officer would review alternatives, approve or reject a plan and confirm completion before the system changed stock.

Reports and audit history would tie these four capabilities together. A report would summarize the situation at a point in time. An audit trail would preserve who changed what, when, and which incident, warehouse or transfer was affected.

## Proposed solution

Use the incident as the starting point for a sequence of decisions. Each person contributes information that the next person needs. The following roles describe the intended division of responsibilities. The demo does not enforce these permissions.

| Person | Main question | Responsibility and handoff |
| --- | --- | --- |
| Incident officer | What happened and where? | Register the report, inspect the affected area, record findings and pass the verified context to logistics. |
| Logistics officer | Will supplies last, and where can we obtain more? | Review usable quantities, estimate demand, compare transfer options and record a decision. |
| Maintenance officer | Which assets can be relied on? | Review condition, document inspections and return equipment to service when appropriate. |
| Administrator | Who can change records and how can decisions be reviewed? | Manage permissions, warehouses, configuration, reporting and audit access. |

### Flow 1 · Original end-to-end workflow

This is the complete product vision. The approval, receipt and stock-update steps are future work.

![Original workflow from sign-in and incident assessment through stock review, recommendation, human approval, receipt and reporting.](diagrams/incident-flow.svg)

If supplies are sufficient, the officer monitors the situation. If a proposal is rejected, the officer revises it or records the unresolved need. If a shipment is approved, stock remains unchanged until completion is confirmed. That separation prevents a proposed delivery from appearing as available stock.

## How the project evolved

For the AWS Winter Hacks submission, the team chose a cold-wave relief scenario. Winter weather changes the delivery time, which changes the required quantity. The seasonal setting therefore changes a real input to the calculation. The repository uses **DefenSight** as the product name and retains the broader emergency logistics vision.

| Original direction | What changed and why |
| --- | --- |
| Broad defence and emergency administration | A fictional shelter, three warehouses and medical kits give a first-time user one decision to follow from start to finish. |
| Four capability areas | Six navigation destinations give users an overview and a shared activity feed alongside the four specialist areas. |
| Asset-level damage analysis and imagery | The working map focuses on reported incidents. Officers enter manual findings. Recorded events replaced the map's fixed sample animation. |
| Predictive AI | The working estimate uses explicit daily use and delivery delay. People can change the assumptions and check the arithmetic. There is no trained model in this build. |
| Multi-warehouse optimization | The backend evaluates one proposed source at a time. The interface for comparing proposals is still a prototype. |
| PostgreSQL, SQLAlchemy and a broad AWS service plan | The current repository supports in-memory storage and a DynamoDB adapter. A serverless deployment template exists. Live AWS operation has not been verified. |
| Desktop operations dashboard | The application uses a sidebar on desktop and a module picker on phones. The written assessment comes before the map on small screens. |
| Dependence on a running backend | A labeled browser sample supports demonstrations when the API is unavailable. Sample changes stay separate from server records. |

### Flow 2 · How the six screens fit together

The diagram shows the information architecture. The dashboard and shared reporting screen explain why the original four capabilities appear as six destinations.

![DefenSight navigation tree with the dashboard, incident intelligence, equipment and inventory, predictions, resource optimization, and reports and audit.](diagrams/navigation.svg)

## Feature list

**Available** means a person can use the feature in the application. **Partial** means a limited workflow exists. **API only** means the backend can answer a request, but the dedicated screen is unfinished. **Planned** describes the original proposal or a later design.

| Area | Available in the current build | Limits and planned additions |
| --- | --- | --- |
| **Dashboard** | Active incidents, medical kit totals, deficit, equipment requiring maintenance, highest-severity pending report, latest activity and refresh. | The browser sample includes a schematic and projected gap. API mode shows coordinates and the current deficit. Live notifications and pending approvals are planned. |
| **Incident Intelligence** | Cesium 3D map, location search, markers, severity filters, registration, map-center coordinates, incident selection, manual findings, verification, reopening a review, conflict checks and replay. | Optional terrain and buildings require configuration. Affected-area overlays are illustrative. Attachments, full incident editing, asset inspections and imagery analysis are planned. |
| **Equipment & Inventory** | Warehouse and item selection, comparison bars, minimums, deficit, spare stock, expiry checks, equipment search and profiles with serial number, condition and health score. | Registration of equipment and stock is API only. QR transactions, maintenance records, batch selection and stock movements are planned. |
| **Predictions** | Partial. The inventory dialog estimates a shortage using the user’s assumptions. A separate maintenance scoring rule is available through the API. | The dedicated screen is unfinished. No trained failure model, historical forecasting, calibrated confidence or automated alerts. |
| **Resource Optimization** | API only. Given one source, destination, reserve, target and capacity, it returns a suggested quantity, projected balances and an explanation. | The interactive review screen exists in the prototype. No saved transfer workflow, cost solver, approval, dispatch or receipt in the application. |
| **Reports & Audit** | Partial. The application displays recent activity. The backend records events for incident changes, inventory and equipment creation, estimates and recommendations. | The feed is general. It cannot reliably attribute every calculation to an incident or signed-in user. Filtered reports, exports and protected audit history are planned. |

## User journey

### Flow 3 · What someone can do today

![Current journey from the dashboard through a saved assessment, inventory review and shortage estimate, ending with the activity feed.](diagrams/current-journey.svg)

### Walk through a cold-wave response

**1. Find the report.** A coordinator opens the dashboard and checks the data-source label. In the browser sample, the priority incident is a cold wave at North shelter. In API mode, the list depends on the server's records. **Review incident** opens the pending report on the map.

**2. Register new information.** For a new case, an incident officer selects **Register incident**, enters a title, category, severity, coordinates and description, and saves. **Use coordinates** fills the map center for review. A new report begins as *Unassessed*. A registration event appears in its timeline.

**3. Record the assessment.** The officer selects **Record assessment**, enters “Shelter entrance inspection requested” and chooses *Under review*. After the inspection, the officer records the outcome and marks it *Verified*. Replay shows the earlier entries without changing the current status. If another reviewer has already updated the case, the server rejects the stale revision. The officer must review the newer entry before resubmitting.

**4. Check supplies.** The logistics officer follows **Check supplies**. The incident title and a return link travel with the screen. The officer selects WH-A and Medical Kit. The warehouse is a user choice. The application does not infer it from the incident coordinates or store a permanent incident-to-warehouse assignment.

**5. Inspect equipment separately.** The officer opens a generator profile to see its location, serial number if recorded, condition and health score. A low score can prompt inspection. It is a recorded value, not a measured probability of failure. The generator does not contribute to the kit count.

**6. Estimate the shortage.** The officer opens **Estimate shortage**, enters 10 units per day and a three-day delay, then selects **Calculate**. The target, reserve and shortage appear together. Changing the delay clears the old result. In API mode, an explicit calculation creates an activity entry. In browser sample mode, the arithmetic runs locally.

**7. Review the record.** The coordinator can return to the incident timeline for findings or open **Reports & audit** for general activity. These answer different questions. The timeline explains changes to one incident. The feed shows actions across the workspace.

**The connected application journey ends here.** A developer can evaluate a transfer through the recommendation API. The separate wireframe demonstrates the intended review experience. Neither route dispatches supplies.

## Worked example

### Why a 30-kit deficit becomes a 60-kit request

Assume the following quantities are usable. The reserve is the amount a warehouse wants to keep after expected consumption.

| Warehouse | Usable kits | Minimum reserve | Short today | Spare above reserve |
| --- | ---: | ---: | ---: | ---: |
| WH-A · North shelter | 20 | 50 | 30 | 0 |
| WH-B · West depot | 150 | 40 | 0 | 110 |
| WH-C · East depot | 90 | 30 | 0 | 60 |
| **Total** | **260** | **120** | **30** | **170** |

The total of 260 kits hides the shortage at WH-A. The coordinator must look at each warehouse separately. WH-B can spare 110 and WH-C can spare 60 without falling below their own reserves. This is potential surplus, not a guarantee of delivery.

| Calculation at WH-A | Normal delivery | Cold-wave delay |
| --- | ---: | ---: |
| Days until resupply | 1 | 3 |
| Demand at 10 kits per day | 10 | 30 |
| Target including 50 in reserve | 60 | 80 |
| Subtract 20 already available | 20 | 20 |
| **Additional kits required** | **40** | **60** |

The delay adds **20 kits** to the normal request. A shortage cannot be negative. If available stock meets or exceeds the target, the result is zero.

### How a proposed shipment is checked

The recommendation API takes the **target of 80**. It subtracts the destination's existing 20 to find the gap of 60. Sending 60 as the target would subtract those 20 twice.

The proposed quantity is the smallest of the source surplus, destination gap and vehicle capacity. For a shipment from WH-B, the three limits are 110, 60 and the selected vehicle capacity.

| Scenario | Suggested quantity | Projected WH-B | Projected WH-A | Still needed |
| --- | ---: | ---: | ---: | ---: |
| Vehicle holds 45 | 45 | 105 | 65 | 15 |
| Vehicle holds 60 | 60 | 90 | 80 | 0 |
| WH-B must retain all 150 | No feasible transfer | 150 | 20 | 60 |

The first proposal brings WH-A above its immediate minimum but still leaves it 15 short of the delayed-delivery target. The stored quantities remain **150 at WH-B and 20 at WH-A** in every scenario. A recommendation records advice only.

### What counts as usable stock

The interface groups rows by warehouse and item name, ignoring case and surrounding spaces. It adds eligible quantities and applies the largest recorded minimum once per warehouse and item. This assumes a common unit and a warehouse-level reserve. The data model does not yet define independent batch reserves.

Expiry dates are valid through the stated day in India. Earlier dates and malformed nonempty dates are excluded. Missing dates are treated as undated. The dashboard and inventory views use the same rule. The backend summary also exposes a separate count of low-stock rows, which can differ from the grouped view.

## How the system works

| Layer | Responsibility |
| --- | --- |
| Browser | React and TypeScript render the dashboard, forms, inventory and history. Vite runs the development server. Shared CSS defines the visual system. |
| Map | CesiumJS displays the globe and markers. OpenStreetMap supplies geographic context and Nominatim supports location search. A real place on the map does not make a fictional report real. |
| Application service | Python FastAPI validates requests, stores records, checks assessment revisions, returns calculations and logs activity. A revision is a record version used to detect conflicting edits. |
| Storage | Local API mode keeps records in the running server process. A browser refresh retains them. Restarting the process clears them. A separate browser-only sample clears on reload. |
| Cloud design | The AWS SAM template defines an HTTP API, Lambda function, four DynamoDB tables and an S3 bucket. The original vision also proposed Cognito for sign-in, S3 evidence uploads and EventBridge for scheduled tasks. End-to-end cloud deployment and permissions remain unverified. |

### How records relate

- **Incident** holds a title, category, coordinates, severity, description and current assessment status. Its ordered history stores timestamps, status and findings. Older seed records may lack an initial event.
- **Equipment** identifies an individual asset and its warehouse. **Inventory** identifies an item, warehouse, quantity, minimum and optional expiry date. They answer different availability questions.
- **Calculation** uses supplied inputs. The shortage rule multiplies daily use by delivery time, adds reserve and subtracts available stock. The current maintenance rule combines health score and operating hours. Both are demonstration calculations.
- **Audit event** records an action, time, record reference and details. The current recommendation references the inventory item. A future saved need and transfer ID would connect that action to an incident, reviewer and final outcome.

### Trust and limits

The current application does not authenticate officers or enforce role permissions. A *Verified* label means a person selected that status in the demo. It does not independently validate the report. The system does not detect damage from imagery, guarantee an item's condition or authorize real-world action. Use synthetic data only.

## Remaining work

1. **Complete the application journey.** Carry the selected incident, warehouse, inventory row and delivery assumptions into a dedicated Predictions screen. When the gap is positive, pass the target to transfer review. Show any remaining shortage and let the reviewer inspect the assumptions.
2. **Make the decision traceable.** Save needs and proposals with stable IDs. Add authenticated reviewers, rejection reasons and receipt confirmation. Recheck stock before moving it, update both balances together and prevent duplicate completion.
3. **Improve the operational records.** Add equipment registration forms, inspection and movement history, QR lookup, expiry-first batch selection, handover summaries and downloadable reports.
4. **Evaluate advanced capabilities.** Compare trained models against simple baselines and test multi-warehouse optimization under capacity, cost and expiry constraints. Weather inputs, notifications, AI-assisted summaries, natural-language lookup, offline review and warehouse visualization remain optional ideas.

**A useful demonstration ends with a decision someone can explain.** For North shelter, the reviewer should be able to explain why 60 kits are needed, why a 45-kit vehicle leaves 15 outstanding, and why there is no change in recorded stock. Those answers are the clearest test of whether the incident, inventory and logistics views tell a consistent story.
