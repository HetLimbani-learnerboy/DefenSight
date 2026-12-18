# DefenSight | Where the project falls short and how to improve it

**Winter Hacks · 18 December 2026 · Rohan checkout at `9036bac`**

The strongest part of DefenSight is its ability to show how a fictional incident was assessed and how much stock a shelter holds. The weakest part is what happens next. A coordinator can calculate a shortage, but cannot yet use the connected screen to compare every source, save a decision and reopen it for the next shift.

**Stage 2 is planned and still locked.** This review describes the current checkout, including work that may still be in progress on personal branches. The [current sprint](TEAM-PLAN.md) must pass the [group release checks](WINTER-FINAL.md#stage-1-exit-gate) before anyone starts improvements. The fixes below are acceptance criteria for future work. This document does not certify completion.

## The decision that should drive the demo

North shelter has 20 usable kits and consumes 10 per day. Its next routine delivery is three days away. The coordinator needs to know when supplies run out, what to request and what one vehicle can cover. A fictional fog delay then pushes delivery back two days.

| Coordinator's question | Original estimate | With fog |
| --- | ---: | ---: |
| When will the shelter run out at the current rate? | 48 hours | 48 hours |
| When is the routine delivery expected? | 72 hours | 120 hours |
| How long could the shelter be without kits? | 24 hours | 72 hours |
| How many kits are needed for consumption plus a 50-kit reserve? | 80 | 100 |
| How many additional kits should be requested after counting the 20 on hand? | 60 | 80 |
| How many can a vehicle carrying 45 kits cover if the source has enough surplus? | 45 | 45 |
| How many are still needed after that offer? | 15 | 35 |

The **24 hours** describe a possible period without supplies. The **15 kits** describe the part of the request one vehicle cannot cover. These answer different questions. Neither proves that a vehicle will arrive before the shelter runs out. The example assumes constant consumption and no earlier delivery. The fog delay is a user-selected scenario.

## What the 57/100 review means

The [official brief](https://www.wemakedevs.org/aws/winter) lists five criteria. The earlier review weighted them equally for internal planning. The usability and video scores were provisional because no independent walkthrough or finished video was evaluated. The target is a way to prioritize work, not a predicted competition result.

| Criterion | Review | Goal | What would justify a higher score |
| --- | ---: | ---: | --- |
| Idea and impact | 14 | 19 | A coordinator can explain why worsening fog changes the request and what remains unresolved. |
| AWS | 7 | 18 | A recorded AWS tool or service executes a real DefenSight request with a visible result. |
| Design and usability | 13 | 18 | A first-time user reaches the correct decision without coaching on a narrow or wide screen. |
| Execution | 14 | 19 | Correct estimates, feasible sources, review history and unchanged inventory survive the tested journey. |
| Demo video | 9 | 18 | A clear recording under three minutes proves the complete workflow and accurately labels limitations. |
| **Total** | **57** | **92** | **Reassess using evidence from the final integrated version.** |

## Problem-by-problem review

### 1. The calculation alone is easy to reproduce in a spreadsheet

The [prediction service](../backend/app/services/logic.py) multiplies average use by delay and adds a reserve. Its maintenance score is also a heuristic. Calling either a trained model would undermine credibility. A coordinator still has to work out the urgency and compare options manually.

**Stage 2 · Rohan and Anuj.** Show time to depletion, time to delivery, hours without supplies and the remaining request. Explain the inputs and assumptions beside the result. Keep the arithmetic transparent. Connect the estimate to the verified report, eligible warehouses and review history.

**Proof.** A user can explain why 20 kits and a reserve of 50 imply a request for 60 after three days. At zero daily use, show no consumption-driven depletion and a reserve shortfall of 30. Keep maintenance scoring out of the main pitch.

### 2. Winter currently changes the story more than the recommendation

Most of the inventory workflow would work unchanged for a retail warehouse. A judge could reasonably ask what makes this a winter project.

**Stage 2 · Harsh and Rohan.** Harsh adds a clearly labeled fictional fog scenario that adds two days to the base delay. Rohan compares the previous and current submitted estimates for the same incident, item and assumptions. Changes clear the actionable recommendation. Only an explicit estimate creates a new result.

**Proof.** Toggle from 3 to 5 and back to 3 days. Exposure changes from 24 to 72 and back to 24 hours. The second estimate raises the request by 20 kits. Repeated toggles never accumulate extra days. A live forecast, occupancy model and weather feed remain future possibilities.

### 3. AWS execution has not been demonstrated

The [SAM template](../infrastructure/template.yaml) and [storage implementation](../backend/app/repositories/store.py) show intended architecture. The [existing demo script](demo/script.md) uses sample data. A successful browser simulation cannot establish that AWS processed a request. This puts prize eligibility at risk.

**Stage 2 · Anuj and Rohan.** Anuj verifies an application route using SAM CLI with isolated fictional records or an already authorized AWS environment. Record the command, runtime, request, returned application data and storage mode. Rohan includes the evidence in the final video. Keep credentials out of frame.

**Proof.** Another teammate can reproduce the request and match the output. Label local SAM and memory storage accurately. Browser reload demonstrates readback while the server runs. Claim durable storage only after independently verifying it. If execution fails, report the blocker and omit unsupported claims.

### 4. The incident, estimate and handoff are disconnected

The [Predictions screen](../frontend/src/needs/index.tsx) exists, even though older documentation describes it as pending. It still imports the [temporary adapter](../frontend/src/needs/adapter.tsx). Its local preview does not save a proposal. A general activity feed cannot tell the next shift which incident a decision belongs to.

**Stage 1 · All four.** Finish the real form, optimization component, backend validation and integration. Verify that a successful API recommendation creates one activity entry and leaves balances unchanged. This is the prerequisite for Stage 2.

**Stage 2 · Rohan, Het and Anuj.** Rohan keeps the explicitly selected shelter and item with the incident during navigation. Het adds Save and review controls. Anuj stores the proposal, inputs, projected balances and decision by incident. Support pending, approved and rejected states. Review is simulated human judgment. Dispatch, receipt, authenticated authority and reconciliation remain outside this sprint.

**Proof.** Save, retry after a lost response, reload the incident and review once. Expect one proposal, one creation event and one review event. Reject a conflicting second review. A different incident must not show this proposal. Recorded balances remain A 20 and B 150.

### 5. The preview can miss a better warehouse

The active adapter picks the first matching row. The [recommendation endpoint](../backend/app/api/routes/optimization.py) evaluates one supplied pair. Neither establishes that the chosen source covers the largest feasible share. Het's [separate component](../frontend/src/optimization/index.tsx) already exists and should be integrated before extending it.

**Stage 2 · Het and Anuj.** Compare eligible same-item sources locally. For each, take the smallest of surplus above reserve, destination need and vehicle capacity, with a floor of zero. Rank by offer descending, then warehouse ID ascending. Explain exclusions and allow manual choice. Anuj rechecks stored values on save. Avoid a write for every candidate.

**Proof.** With B holding 150 and reserving 150, C holding 120 and reserving 40, and capacity 60, C should offer 60 regardless of input order. Restore B's reserve to 40 and B wins the tie. If every source is infeasible, clear the old suggestion. Never describe this as the fastest route.

### 6. Inconsistent calculations can give a misleading answer

| Issue and consequence | Proposed fix and owner | Acceptance check |
| --- | --- | --- |
| The API uses integer truncation and the browser sample truncates too. A 0.9-kit need disappears. | **Stage 2 · Anuj and Rohan.** Use consistent decimal arithmetic and round demand up to the next whole kit before adding the integer reserve. | At the reserve level, 0.3 kits/day for 3 days requires 1 kit in both modes. Exactly 3 kits remains 3. |
| [Inventory](../frontend/src/inventory/stock.ts) considers expiry, while Predictions reads recorded quantity. Unusable stock can hide a shortage. | **Stage 2 · Rohan, Het and Anuj.** Apply the same expiry rules to calculations, ranking and server validation. Show recorded and usable stock separately. Block ambiguous duplicate rows. | An expired source cannot supply kits. Expired destination stock cannot satisfy demand. An ambiguous pair requires correction before saving. |
| [Dashboard](../frontend/src/Dashboard.tsx) and backend summary use verification to count open incidents. A confirmed emergency can disappear from the active count. | **Additional recommendation, outside current file ownership.** Rohan should coordinate an explicit scope change before editing Dashboard. First label the metric “Awaiting verification.” Later track resolution separately from evidence verification with Anuj. | A verified but unresolved emergency remains active when lifecycle tracking exists. Until then, describe the count only as a verification queue. |
| A slow response or a changed balance can make an old recommendation look valid. | **Stage 1 and 2 · All four.** Clear results on edits, ignore late responses, prevent duplicate saves and recheck the proposal against stored rows. | Switch incidents mid-request and change stock before saving. Ignore the old response and require a fresh estimate on conflict. |

### 7. The map does not yet explain the supply decision

The [incident map](../frontend/src/components/IncidentMap.tsx) supports location and selection. A marker alone does not explain which warehouse could help. Map polish can consume time needed for the decision itself.

**Stage 2 core · Rohan and Het.** Show the named incident, selected shelter, source, constraints and remaining need together in the decision view. Keep the manual warehouse choice visible. **Optional follow-up** after ownership approval and reliable coordinates are available, show eligible and excluded locations with a legend. Do not infer routes or arrival times from pins.

**Proof.** With the map unavailable, a user can still identify the chosen source and explain its limit. If a map enhancement ships, its labels agree with the comparison table.

### 8. Too many modules compete for attention

Incident registration, equipment health, inventory, prediction, maps and reports can consume the entire recording before the viewer learns what changed. The defence-oriented name also needs immediate context.

**Stage 2 · Rohan.** Use “DefenSight — Winter Relief Decision Support” in the writeup and opening frame. Follow one coordinator from one saved incident to one decision. Keep equipment and maintenance features available outside the main demonstration. Update the implementation map and API examples after integration.

**Proof.** Within 12 seconds the viewer knows who needs help, when supplies run out and when the routine delivery is due. End with the unresolved gap. Avoid time spent opening and closing unused forms.

### 9. Usability and impact are still assumptions

The earlier build and six automated tests passed, but they did not establish that an unfamiliar coordinator could finish the task. The original review did not include a live usability session, verified deployment or finished recording.

**Stage 2 · Rohan coordinates, each owner fixes their area.** Ask an unfamiliar volunteer to use fictional records and answer “Which warehouse would you choose, how many kits can it offer, and what remains after fog delays delivery?” With consent, record elapsed time, incorrect choices, assistance and one change to retest. Exercise keyboard navigation, 390 px and 1440 px widths, empty records, loading, failure and recovery.

**Proof.** Record what the volunteer actually did. Check sample and offline mode for zero API writes, including after reconnect. Report observed task results and limitations. One walkthrough cannot establish lives saved, field readiness or population-wide time savings.

## What earlier winners teach us

The [First Commit gallery](https://www.wemakedevs.org/aws/first-commit/projects) highlights Suraksha, Beacon Night Shift and CampusEvac. Suraksha makes the beneficiary easy to identify. Beacon names a concrete moment of need. CampusEvac received Best UI. The [Environmental Hacks gallery](https://www.wemakedevs.org/aws/env/projects) includes The Vayu Project and WristHeat. WristHeat makes the environmental condition central to its pitch. These are observations about published positioning, not independent tests of their systems.

For DefenSight, the equivalent opening is **“The shelter has 48 hours of supplies. The truck is 72 hours away.”** Demonstrate what changes when fog pushes that to 120 hours. Show the source constraint, the remaining gap and actual AWS execution. This gives the viewer a decision to remember.

## What to protect if time runs short

1. **Finish Stage 1 first.** All four owners sign off on one integrated version. Preserve incident history, explicit submissions and the separation between sample and API records.
2. **Protect the core improvements.** Prioritize verified AWS use, accurate calculations, winter comparison, source ranking and a legible recording. Record the tested commit, environment, expected result and observed result for each critical case.
3. **Keep the proposal work together.** If the [schedule requires reduced scope](WINTER-FINAL.md#clock-and-cuts), omit new proposal routes and review controls together. Show the Stage 1 recommendation event and explain that review remains manual.
4. **Keep claims within the evidence.** Follow the [165-second recording plan](WINTER-FINAL.md#aws-and-judging-evidence). Check playback, repository access, writeup and student verification before submission. Re-score only the features demonstrated.

See the [Stage 2 ownership table](WINTER-FINAL.md#stage-2-ownership) for exclusive paths and the [acceptance cases](WINTER-FINAL.md#acceptance-evidence) for shared fixtures. This review adds no new write permissions or assignments.
