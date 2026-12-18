# DefenSight contributor guide

Start with the [project overview](docs/PROJECT-OVERVIEW.md) for the original idea, product decisions, feature scope and illustrated user journey.

Read [Start here](docs/START-HERE.md) for current features, implementation files and the local walkthrough. [Design](docs/DESIGN.md) describes intended interactions. [Product flow](docs/PRODUCT-FLOW.md) is the planning baseline. Check the code if a document appears stale.

## Working on Rohan

- Check `git status -sb` and fetch origin before integration. The shared branch is now `main`. Use the exact personal branch name `Rohan` for Rohan's work. Keep other contributors' work intact.
- With a clean working tree on Rohan, sync after merged PRs using `git merge -X ours origin/main`. This favors Rohan for conflicting hunks while bringing in compatible changes. Inspect remaining conflicts and recheck shared contracts. Do not use the ours merge strategy, which discards all incoming changes.
- Push Rohan and open a PR into main when requested. Merge only on explicit instruction. Preserve Rohan. Keep local logs, secrets, generated bundles and incidental TypeScript build metadata out of commits.

## Development and verification

- Frontend uses React, TypeScript and Vite. Reuse the [shared components](frontend/src/components/ui.tsx) and [tokens](frontend/src/styles.css). Scope new screen styles to the module. Keep Cesium lazy-loaded. The hash router is in App.tsx.
- Distinguish browser sample state from API records. Never submit a sample write to the API. Estimates and recommendations create audit entries, so avoid requests on render or input change.
- From frontend run `npm run build`. With Node 24 run `node --test src/inventory/stock.test.mjs`. From backend with the virtual environment active run `python -m pytest -q` after installing requirements-dev.txt.
- Exercise the affected steps in the [walkthrough](docs/START-HERE.md#five-minute-walkthrough) with fictional data. Check a phone width and desktop, loading, unavailable and empty records. Document any untested integration.
- When behavior changes, update the current implementation map and relevant API or test examples. Keep planned features distinct from shipped ones.
