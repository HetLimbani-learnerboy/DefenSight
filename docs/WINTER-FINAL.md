# Winter Hacks | From 57 toward 90+

This is a proposed sprint, not a description of shipped features. The 57 is an internal review. A 90+ target is aspirational. The [event brief](https://www.wemakedevs.org/aws/winter) gives five criteria without numeric weights. The deadline is Sunday 20 December 2026 at midnight IST. Aim to submit by 21:00 IST that day. The recorded demo must be under three minutes. Eligible AWS use and student verification matter even with a strong product.

**Start with [the current sprint](TEAM-PLAN.md).** Copy your own prompt in full from [Rohan](prompts/Rohan.md), [Het](prompts/Het.md), [Anuj](prompts/Anuj.md) or [Harsh](prompts/Harsh.md). Run it again after the group handoff. No one starts Stage 2 in the same run that completes Stage 1.

## Stage 1 exit gate

At the Dec 18 review, origin/main at fdc116b had the Predictions adapter and Het's module, but no needs-form folder or dedicated backend recommendation tests. This says nothing about unpushed work. Inspect the latest files before implementing anything. Preserve current work and verify completed pieces instead of rebuilding them.

| Owner | Evidence required from the current sprint |
| --- | --- |
| Harsh | Actual form export and preview, valid/invalid inputs, empty state, covered and shortage results, edits invalidate results |
| Het | Actual optimization export and preview, typed live client, local-only sample, 45/60/infeasible, stale responses, failure and retry, narrow and wide screens |
| Anuj | Full backend suite, validation and isolated fixtures, one event on success, none on rejection, balances unchanged |
| Rohan | Real imports of both teammates' components, no active stand-ins, incident to estimate to proposal to activity in API mode, separate sample run, build, inventory tests, responsive walkthrough, accurate checklist and script |

1. Each owner hands Rohan their branch, reviewed commit or PR, checks with results, and outstanding defects. Stage 1 work can continue concurrently. Owners fix their own failures. A finished owner may review Stage 1 or wait. No improvement scaffolding, dependencies, AWS setup, design work or feature branches yet.
2. After authorized merges to main, Rohan tests one clean integrated commit. From frontend run `npm run build` and with Node 24 `node --test src/inventory/stock.test.mjs`. From backend with its dev virtual environment run `python -m pytest -q`. Exercise the [walkthrough](START-HERE.md#five-minute-walkthrough) at 390 and 1440 px, including loading, empty, unavailable, retry and stale edits. Use fictional API fixtures. Check actual requests and audit deltas. Sample/offline mode makes zero writes. Recheck all [worked cases](TEAM-PLAN.md#independent-checks).
3. Only after all four confirm completion and all checks pass, Rohan alone prepares **docs/demo/stage-1-pass.md** in a separate documentation-only change. Do not create it in advance. Include the exact lines below with a real full SHA, then four named sign-offs with commit references and check results, integrated evidence, date/time IST and zero open Stage 1 blockers. No secrets. Obtain normal merge authorization. The gate opens only when this evidence is on origin/main.

```text
Stage 1: PASS
Baseline: <40-character tested main SHA>
```

4. Each owner fetches origin and reads `git show origin/main:docs/demo/stage-1-pass.md`. Check all evidence, then run `git merge-base --is-ancestor <baseline> origin/main` and `git merge-base --is-ancestor <gate-commit> HEAD` using actual hashes. Find the marker commit with `git log -1 --format=%H origin/main -- docs/demo/stage-1-pass.md`. Both ancestry checks must exit 0. At release the only difference from tested baseline to marker must be the evidence file. Missing, stale, revoked or incomplete evidence, fetch failure or regression keeps everyone paused on improvements. Rohan coordinates re-test and replacement evidence after a fix. This is a team procedure, not a server-enforced branch protection rule.

## Clock and cuts

All times IST. Times are targets, never permission to bypass the gate. Confirm availability at each handoff. Keep personal branches Rohan, Het, Anuj and Harsh, one checkout each. Use main as the PR target. No automatic commits, pushes or merges.

| Window | Deliverable |
| --- | --- |
| Dec 18, 20:30–23:30 | Finish existing assignments, review current PRs, exchange check results. Rohan stages integration once exports exist. |
| Dec 19, 08:00–10:00 | Finish current integration, resolve failures, collect sign-offs and publish gate evidence through normal review. |
| Dec 19, 10:00–13:00, only if released | Parallel first pass. Rohan builds incident context and forecast, Het compares sources, Anuj tests rounding and AWS execution, Harsh adds the delay scenario. |
| Dec 19, 14:00–18:00 | Rohan connects the scenario, Het implements proposal review controls, Anuj implements storage and review routes, Harsh checks accessibility and hands off. Exchange fixture results by 16:00. |
| Dec 19, 18:00–21:00 | Review independent changes, integrate in order below, run full scenario and record AWS evidence. Log failures by owner. |
| Dec 20, 08:00–11:00 | Fix blockers. Observe one unfamiliar user trying the task without coaching. Record time, errors and one improvement with consent. Retest. |
| Dec 20, 11:00–13:00 | Freeze features. Run final verification on one SHA. Rohan updates docs, script and submission writeup. |
| Dec 20, 13:00–17:00 | Record, edit and export. Anuj verifies AWS claims, Het checks numbers, Harsh checks legibility, Rohan owns final cut. |
| Dec 20, 17:00–21:00 | Review full playback and repository, check access in a signed-out window, complete student verification for each member, submit repo, writeup and video via the authorized team member. Save confirmation. Leave remaining time for upload failures. |

**If late:** After a noon Dec 19 release, cut map enhancements, extra charts and additional scenarios. After 18:00 Dec 19 retain only verified AWS use, forecast, delay comparison, source ranking and correctness fixes. Drop the entire new proposal API and review UI together. Keep Stage 1 recommendation and activity. Rohan announces one common scope before work resumes. At freeze, omit incomplete features from the release and video. If the gate never opens, present only verified Stage 1 behavior and disclose any missing AWS evidence. Never sacrifice verification, video or submission time to chase a score.

## Stage 2 ownership

Keep approximately 30/30/30/10 of the team effort. These are exclusive write boundaries, including tests and fixtures. Shared dependencies, global CSS, lockfiles, inventory logic and router changes outside these assignments are frozen. Report a contract issue to Rohan before changing an interface. No cross-folder fixes. Each owner supplies a short handoff with branch, SHA when available, checks, evidence and limitations.

| Owner | Exclusive write paths | Order and effort budget |
| --- | --- | --- |
| Rohan | Stage 1 paths plus docs/START-HERE.md, docs/API-EXAMPLES.md and README.md | 3h context and forecast, 2h integration and tests, 4h walkthrough, docs, video and submission coordination |
| Het | frontend/src/optimization/ | 3h local comparison, 3h save and review client, 3h preview, error and regression tests |
| Anuj | backend/ and infrastructure/ | 2h AWS proof, 2h calculation and validation, 3h storage and routes, 2h tests and evidence |
| Harsh | frontend/src/needs-form/ | 1h delay scenario, 1h comparison and accessible labels, 1h preview and phone checks |

**Merge order.** Harsh and Anuj may land independently. Het's save UI follows Anuj's tested endpoints. Rohan integrates last and updates all shared documentation. Use backward-compatible optional props and local fixtures until integration. On clean Rohan fetch and sync after authorized merges with `git merge -X ours origin/main`, inspect conflicts and recheck contracts. Never discard a teammate's work. Rerun the gate test suite and new cases on the final candidate.

## Stage 2 shared contract

### One shelter and one decision

Rohan carries the saved incident ID into Predictions and displays its title alongside the chosen shelter and item. Retain the explicit row selection for this incident during navigation. Clear it on incident or data-source change. Never infer a warehouse from a map pin. Reuse inventory expiry rules. For this sprint support one eligible row per warehouse and item. Exclude expired rows and block ambiguous duplicates with an explanation. Anuj validates the same rules on save. Keep the original recorded balances visible.

Use the Stage 1 form props unchanged. Harsh's "Fog adds 2 days" toggle derives effective days from the base field, never accumulates on repeated toggles, calls onChange and requires explicit Estimate. Pass effective days through the existing callback. Harsh retains the prior submitted delay for context. Rohan owns the last successful comparison for the same incident, row, stock, reserve and daily use. Label it previous, never actionable. Clear actionable results on every edit and ignore late responses.

Rohan and Anuj use demand = daily use × days, whole target = minimum + ceil(demand), shortage = max(0, target − usable). Use consistent decimal arithmetic for fractional rates. Time to depletion in hours = 24 × usable / daily use. Exposure before delivery = max(0, 24 × days − time to depletion). Zero use means no consumption-driven depletion and zero exposure. Reserve shortfall and physical stockout are different. These are illustrative estimates assuming steady use and no earlier deliveries.

### Source comparison and review

Het ranks other eligible same-item warehouses locally by largest feasible offer, then warehouse ID ascending. Offer = max(0, min(stock − reserve, target − destination stock, capacity)). Default to each recorded reserve. Never reduce below that minimum. Show excluded reasons, tied constraints, projected balances and remaining gap. Allow manual selection. Do not claim fastest delivery or optimal routes. Never POST per candidate.

Rohan passes one optional prop to Het's existing component, `scenario?: { dailyUse: number, days: number }`. Missing scenario preserves Stage 1 behavior. Het owns the typed client within optimization/. Anuj preserves both existing endpoints and adds the following only in full scope. Use the existing API base convention. All IDs are strings. Fictional live records only.

| Request | Response and behavior |
| --- | --- |
| POST /api/proposals | Body fields incident_id, source_id, destination_id, daily_use, days, reserve, capacity, expected_offer, expected_target, request_id. IDs refer to existing records. Return the saved proposal. |
| GET /api/proposals?incident_id=… | Return a JSON array of matching proposals, newest first. No writes. |
| POST /api/proposals/{id}/review | Body field status is approved or rejected. Return the updated proposal. Only pending may transition. No dispatch or stock change. |

Proposal response = all create fields plus id, status (pending, approved, rejected), created_at (UTC ISO string), offer, target, source_after, destination_after and remaining_gap. Recompute from storage. Unknown records return 404, invalid or infeasible requests 422, stale figures or conflicting transitions 409. Same request_id and payload return the original proposal without duplicate events. Reuse the ID after a lost response. Audit creation and review once each with distinct actions proposal.created and proposal.reviewed. Keep recommendation separate. Avoid double submissions. Show review as a demonstration decision without claims of authentication. In sample mode simulate locally with explicit labels and zero API writes. Never send sample IDs during reconnect.

### Acceptance evidence

| Test | Expected result |
| --- | --- |
| WH-A 20 kits, minimum 50, 10/day, 3 days | 48h to depletion, delivery in 72h, 24h exposure, target 80, need 60 |
| WH-B 150, reserve 40, capacity 45 | Offer 45, projected B 105 and A 65, gap 15 |
| Fog changes 3 to 5 days | 120h to delivery, 72h exposure, target 100, need 80, offer 45, gap 35. Toggle off restores 3 days. |
| Capacity 60 at 3 days, then B reserve 150 with no other source | First gap zero, then infeasible with no stale offer |
| Add WH-C 120, reserve 40, capacity 60, B reserve 150 | C wins regardless of row order. Restore B reserve 40 and B wins the tie. Expired C cannot supply. |
| Use 0 with 20 on hand and minimum 50 | Zero exposure, reserve shortage 30. At 50 on hand no proposal. |
| Use 0.3 for 3 days at minimum | Demand 0.9, replenish 1. No fractional kit transfers. |
| Save, retry same request, reload by incident, review twice | One proposal, one creation event, one review event, conflicting second review blocked, inventory still A 20 and B 150 |
| API failure, empty records, rapid switch, sample reconnect | Clear next action, no stale suggestion or cross-mode writes |

### AWS and judging evidence

Anuj first verifies actual AWS tooling with the existing SAM template. Prefer a recorded SAM CLI build and local invocation of a real application route using isolated memory fixtures and local environment overrides. Verify returned application data and show the corresponding request in the recording. A template or screenshot of installed tools alone is insufficient. If local prerequisites fail, use an already authorized working AWS environment if available. Do not provision billable resources, expose credentials or imply cloud persistence from a local run. Report a blocker immediately if neither works. Rohan includes only observed behavior in the video.

Internal target, 92/100 if demonstrated convincingly. Re-score from evidence at freeze. These are goals, never guaranteed points.

| Criterion | Target | Evidence to capture |
| --- | ---: | --- |
| Idea and impact | 19 | One coordinator, 24h exposure becoming 72h, observed user feedback without invented impact |
| AWS | 18 | Show actual AWS execution, request and response, runtime and storage mode |
| Usability | 18 | Uncoached task, readable phone and desktop, visible next action and no stale result |
| Execution | 19 | Reproducible calculations, constraints, saved decision readback, unchanged balances, rejection paths |
| Video | 18 | 165 seconds, legible captures, truthful claims, working links |

**Recording order:** 0–12s shelter dilemma, 12–32s verified incident and shelter selection, 32–55s depletion and reserve math, 55–80s compare sources and constraints, 80–102s fog change, 102–125s save and reopen review if shipped, 125–153s actual AWS evidence, 153–165s remaining gap and human decision. If scope drops, substitute the verified recommendation activity and state what remains manual. No invented weather feed, trained model, deployment, approval authority or delivered stock.
