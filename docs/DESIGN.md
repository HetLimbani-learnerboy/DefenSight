# DefenSight design system and information architecture · v1

> Design reference. [Start here](START-HERE.md) tracks the running application. The prototype and its review scenarios include future work.

[Open the interactive wireframes](wireframes.html) in a browser. The file runs offline. Start with **Review incident** and follow the cyan actions. Use **Reset scenario** to discard changes. The PNGs below show each screen before recording a plan.

## Navigation and content ownership

Keep six destinations in a persistent sidebar. A coordinator can jump to any module or follow an incident from intake through review. Use the same order in the phone selector. The breadcrumb retains the full module name. Each screen title describes the current task.

| Module and prototype fragment | Screen hierarchy and primary action | Desktop | Phone |
| --- | --- | --- | --- |
| Dashboard · #dashboard | District totals → incident map and priority assessment → latest activity. Review incident. | [1440](previews/1-1440.png) | [390](previews/1-390.png) |
| Incident intelligence · #incidents | Selected incident → access report and verification → history. Check supplies. | [1440](previews/2-1440.png) | [390](previews/2-390.png) |
| Equipment & inventory · #inventory | Warehouse balances → reserves and equipment checks → equipment profile dialog. Estimate shortage. | [1440](previews/3-1440.png) | [390](previews/3-390.png) |
| Predictions · #predictions | Delivery scenario → normal vs delayed demand → calculation. Review transfer. | [1440](previews/4-1440.png) | [390](previews/4-390.png) |
| Resource optimization · #optimization | Source and capacity → proposed quantity → outstanding need and projected balances. Record recommendation. | [1440](previews/5-1440.png) | [390](previews/5-390.png) |
| Reports & audit · #reports | Incident summary → current recommendation → chronological events. Print summary or reopen review. | [1440](previews/6-1440.png) | [390](previews/6-390.png) |

### Relationships and navigation rules

- Incident owns assessments and needs. Each need references one item and receiving warehouse. Inventory owns stock and reserves. Equipment profiles use separate serial IDs. Predictions read a need and its assumptions. A recommendation adds a source and capacity. Reports read these records and their events.
- Preserve incident ID, receiving warehouse and item across modules. In production, direct entry without context opens a selector. Never silently select a different incident. Browser Back restores the previous screen and unsaved settings within the session.
- For a new incident, use the same form pattern as Edit. Include title, category, location, description and severity. Create as unassessed, review, then verify. Editing a verified assessment returns it to review. Verification does not authorize transfers.
- Incident officers own assessment changes. Logistics officers review transfers. Maintenance officers maintain equipment history. Administrators manage access outside the six task screens. Read-only users see status in place of mutation controls. The server must enforce permissions.
- On phones use Dashboard, Incidents, Inventory, Predictions, Transfers and Reports. Prioritize the written assessment above the map. Keep figures and units together. Show one column of panels with two summary tiles per row.

## Visual language

Retain the repository's typography and navy palette. Local previews use system fallbacks when the fonts are absent. Reserve bright cyan for navigation, key figures and the next action.

| Token | Value | Usage |
| --- | --- | --- |
| Canvas / navigation / panel | #09121E / #0C1826 / #101F30 | Page, rail, cards and dialogs |
| Divider / control border | #293D51 / #476178 | Group rows and frame inputs |
| Primary / muted text | #EDF5FF / #A1B6CB | Values and supporting labels |
| Accent / on accent | #5CDEEE / #052330 | Primary button, active section |
| Attention / critical / success | #FFCA72 / #FF9097 / #70E2B1 | Pending or partial, blocked or critical, verified or covered. Always pair with words. |
| Headings | Space Grotesk 600, 26–36 px | One page title, 1.3 line height |
| Content | DM Sans 15/22.5 px, 13 px secondary, 17 px section title | Tabular numerals, 30 px totals, 42 px decision quantity |
| Geometry | 4 px base, 8 px controls, 14 px card radius, 16 px gutters, 20 px panel inset | Compact rows and flat panels |
| Layout | 232 px rail, 1.55:1 panel columns | Stack panels at 1100 px, replace rail at 760 px. Phone inset 14 px. |

## Interaction specification

| Component | Default | Exceptions and recovery |
| --- | --- | --- |
| Summary tile | Label, value with units, scope | Skeleton during load. Use Unavailable for failed reads. Keep the last known value with timestamp if stale. |
| Incident map and list | One selection drives both marker and detail | Provide a keyboard list and coordinates when maps fail. With no incidents offer Report incident. |
| Forms and dialogs | Explicit labels, one primary action, Cancel or Escape | Preserve input and focus the first invalid field. Return focus to trigger on close. Prevent duplicate saves. |
| Stock comparison | Values on a common scale with nearby reserve figures | Empty warehouse offers a warehouse switch. Exclude expired stock once batch data exists. |
| Scenario controls | Recompute local preview on change | Invalidate old results. Announce revised totals politely. If demand is covered, skip transfer review. |
| Recommendation | State the limit, remaining gap and both projected balances | No capacity blocks recording. On changed stock reload and require review. On write failure keep settings and offer retry. |
| Activity | Newest first, with human-readable action | Production events require actor, timestamp and linked IDs. Retry reads independently of writes. |

Use native controls, visible 3 px amber keyboard focus, 44 px minimum targets and a logical tab sequence. Provide text alternatives to every chart. Respect reduced motion by skipping camera flights and animated transitions. Use 150 ms transitions for hover and selection otherwise.

## Handoff and review

The prototype starts with a single existing incident and editable title and severity. It simulates verification, equipment inspection details, changing delays, recommendation recording and printing. Reload clears all changes. The schematic replaces Cesium for layout review. Registration, live data, authentication, real forecasts, approval, receipt and durable history remain implementation work.

The current recommendation endpoint logs each request. Keep what-if previews local. On Record, submit once and display the server result. If the result differs from preview, flag the change and require another review before any later approval. Never display a simulated audit record as a persisted transaction.

| Walkthrough | Expected evidence |
| --- | --- |
| Change delivery from 1 to 3 days | Shortage increases from 40 to 60 kits. |
| Record 45 from West | Report shows 15 outstanding. Inventory stays at 20 and 150. |
| Return to review and choose 60 | Gap closes in preview. Prior activity remains visible. |
| Choose 5 days, East and capacity 90 | East retains 30. Only 60 can move, leaving 20 outstanding. |
| Choose unavailable vehicle | Proposal is zero and recording is unavailable. |
| Edit the incident after verification | Assessment reopens and the current recommendation clears. |

See [product flow](PRODUCT-FLOW.md) for API mapping, scope and the hackathon demo.
