# Development plans

One plan per phase of `docs/backend-phases.md`, named `phase-NN-<slug>.md` (for example `phase-02-volcano-watcher.md`).

- **Before coding:** write the plan and agree on it.
- **While coding:** record any change to the plan under Deviations.
- **At close:** set Status to Done, fill in Result (test counts, manual check), list what is carried forward, and update `docs/feature-map.md`.

Commands for running the server, the tests and the manual-check scripts: [how-to-run.md](how-to-run.md). Add new scripts there as phases add them.

## Template

```markdown
# Phase N: <feature IDs and names>

> **Status:** Planned | In progress | Done, <date>
> **Features:** <IDs from docs/feature-map.md>
> **References:** docs/backend-phases.md Phase N; docs/backend_architecture.md §…

## Context
Why this phase, and what it must achieve.

## Scope
Features and the modules each one touches.

## Design
Per module: what it does and the key decisions.

## Tests
Automated cases to write.

## Manual check
Steps for a person to run against the live app or API, with an example input for every call
(request body, query values, `.env` lines or script arguments) and the expected answer.

## Exit
Criteria from docs/backend-phases.md.

## Deviations
Changes from the plan or the architecture doc, and why.

## Result
Test counts, manual-check outcome, what is carried forward.
```

## Index

| Phase | Plan | Status |
|---|---|---|
| 0 | Project skeleton (no plan written) | Done |
| 1 | [phase-01-magma-client.md](phase-01-magma-client.md) | Done |
| 2 | [phase-02-volcano-watcher.md](phase-02-volcano-watcher.md) | Done |
| 3 | [phase-03-auth.md](phase-03-auth.md) | Done |
| 4 | [phase-04-draft-generator.md](phase-04-draft-generator.md) | Done |
| 5 | [phase-05-workflow.md](phase-05-workflow.md) | Done |
| 6 | [phase-06-area-villages.md](phase-06-area-villages.md) | Done |
| 7 | [phase-07-receipts.md](phase-07-receipts.md) | Done |
| 8 | [phase-08-verification-outputs.md](phase-08-verification-outputs.md) | Done |
| 9 | [phase-09-landslide-earthquake.md](phase-09-landslide-earthquake.md) | Done (live check pending) |
| 10a | [phase-10-deploy.md](phase-10-deploy.md) | In progress |
