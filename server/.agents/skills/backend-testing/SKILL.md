---
name: backend-testing
description: Write, review, and run pytest tests for Python backend behavior, especially FastAPI contracts, PostgreSQL transactions, SQLAlchemy persistence, and async workflows. Use for feature coverage, regression tests, and diagnosing integration failures.
---

# Backend testing

Start with the promise a caller relies on. For a write, identify what should be durable after success and what must remain true after rejection, failure, or retry.

## 1. Inspect before writing

- Read repository instructions, dependency pins, pytest configuration, CI commands, nearby tests, and the fixtures they use. Identify async plugins, markers, database provisioning, migrations, and cleanup. Check existing changes before editing.
- Trace a real request through validation, authentication, authorization, business rules, transaction boundaries, and external effects. Inspect schema constraints and deployed isolation assumptions. Derive expectations from requirements and public contracts. If those conflict with implementation, surface the discrepancy.
- Before starting the app or importing modules that connect on import, establish where **every** database connection goes, including migrations, workers, and cleanup. Use an explicitly provisioned disposable test database with test-only credentials. Never connect to production, fall back to a default application URL, or trust a database name suffix alone. If isolation cannot be established, stop database work and run any independently safe tests. Keep credentials, cookies, tokens, and connection strings out of fixtures committed to source, assertion diagnostics, and reports. Use synthetic credentials when exercising login.
- Establish the focused baseline. For a discovered bug, add a regression case and observe it fail for the expected behavioral reason on the affected version when available. Keep the regression after the fix. Within a tests-only task, report a confirmed defect. Never change production logic or weaken an existing assertion merely to obtain a pass.

## 2. Choose the layer that can prove the claim

| Claim at risk | Exercise | Evidence to collect |
| --- | --- | --- |
| Pure calculation, normalization, or state transition | Unit test with explicit inputs | Expected value or domain error, including the boundary where the answer changes |
| SQL predicate, constraint, ordering, migration compatibility, or atomic write | Real service/repository with migrated PostgreSQL | Exact records visible to the appropriate reader, including unaffected rows |
| HTTP contract, account isolation, validation, or request-scoped transaction | Request through FastAPI and real dependencies for the behavior under test | Status, public response fields or error, and persisted or withheld effects |
| Remote service times out, rejects input, or returns malformed data | Exercise the caller with a controlled provider adapter or transport | Public outcome, durable state, and relevant requests, retries, or suppressed side effects |
| Competing updates, duplicated delivery, or retry after uncertain success | Independent clients/transactions against PostgreSQL | Allowed outcomes and final invariant across all attempts |

Prefer PostgreSQL integration over mocking SQLAlchemy whenever the outcome depends on SQL or commit behavior. Keep combinatorial pure-rule cases at the unit layer. Add an HTTP case when wiring or translation introduces a distinct risk. Reuse the closest existing fixtures and cover each behavior where a realistic defect would make the test fail.

## 3. Design the cases

- Cover success, negative inputs, edge cases, boundaries, and failure paths. Choose concrete values at and on either side of meaningful limits, including units such as bytes or time zones when the contract uses them. Parametrize cases sharing one setup and assertion. Give cases readable IDs and keep different workflows separate.
- For protected operations, exercise anonymous, invalid/expired session, authorized owner, and insufficient privilege or foreign owner as applicable. Use two real identities with independent credentials. Verify protected reads, list filtering, rejected mutations, sensitive-field omission, and origin or tenant enforcement where the contract requires them. Preserve the real authentication path for tests claiming to verify it.
- For each state-changing operation, assert the response and inspect resulting state. For a rejected operation, compare the relevant before/after values and effect counts. For multi-step writes, induce a failure **after an earlier write has succeeded inside the transaction**. Inspect committed state from a fresh transaction. Account for intentionally durable effects such as failure audit records.
- Where requests may overlap or replay, test the documented idempotency scope, repeated key and payload, conflicting payload if defined, and the concurrent case. State which effects may occur once or multiple times. See [transaction and race patterns](references/transactions.md).
- Mock external email, payment, queue, clock, or HTTP dependencies at their actual boundary. Keep the caller, serialization, persistence, and error mapping real when they are under test. Assert meaningful external effects, such as which message was queued and whether a duplicate was suppressed.

## 4. Implement and run

Use function-scoped mutable data by default. Share expensive infrastructure at a broader scope only when rows, sessions, identities, overrides, and worker resources remain isolated. Pair each acquisition with cleanup immediately so later setup failures cannot leak resources. Control clocks and identifiers where values affect outcomes. Tests must pass individually, in any order, and under the project's configured parallel execution.

For synchronous HTTP tests, use a context-managed FastAPI TestClient when lifespan matters. For async workflows, use the configured pytest async plugin and await the real operation. Keep loop-bound resources on their owning loop and give concurrent actors independent sessions. Read [HTTP and async examples](references/http-and-async.md) when choosing a client, overriding a dependency, or checking committed data.

Run the relevant tests first, then the full backend suite using the project's environment and CI settings. Inspect collection, skip reasons, unexpected passes, warnings about unawaited work, and actual database-backed execution. Diagnose failures without masking them through retries, skips, weaker assertions, or broad exception matching. If execution is blocked, report partial verification and the exact prerequisite.

## Anti-patterns to catch in review

- A status-only assertion lets an endpoint return success after dropping the write. Check a fresh read and associated effects.
- A shared authenticated client can silently turn a cross-account case into an owner case. Give each actor a separate cookie jar.
- Mocking commit, using SQLite for PostgreSQL semantics, or reading an ORM identity already in memory can hide persistence failures.
- Timing sleeps, ordered tests, giant autouse setups, and generic CRUD test builders obscure preconditions. Keep the actor, action, and expected outcome visible.
- A coverage percentage, snapshot of incidental fields, or repeated test at another layer adds little evidence by itself. Use coverage gaps to identify missing behavior. Avoid arbitrary case quotas.

## Mandatory completion checklist

- [ ] Compared the cases with actual contracts, fixtures, schema, and existing coverage.
- [ ] Established safe database targets and cleanup before execution. Checked secret handling and restoration of overrides.
- [ ] Exercised success, rejection, boundaries, and failures. Checked identity, ownership, state, rollback, async lifecycle, concurrency, and replay wherever applicable.
- [ ] Added regression coverage for discovered defects. Recorded any unverified reproduction.
- [ ] Reviewed assertions for observable behavior and duplication. Preserved valid existing assertions and stayed within the requested production-code scope.
- [ ] Ran focused tests and the full suite. Report commands, actual counts, failures, skips/xfails where present, and whether real PostgreSQL cases ran.
- [ ] Report remaining behavioral gaps, untested risks, and blocked checks. Report measured coverage only when collected. Never infer a pass or fabricate results.

For provenance or version-specific details, consult the [testing sources](references/sources.md).
