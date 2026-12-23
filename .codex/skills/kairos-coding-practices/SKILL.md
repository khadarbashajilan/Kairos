---
name: kairos-coding-practices
description: Implement, fix, refactor, or review Kairos code using its React, FastAPI, and PostgreSQL conventions. Use for application changes, API contracts, migrations, and verification.
---

# Kairos coding practices

## Start with the current behavior

- Read the applicable `AGENTS.md`, check Git status, and trace the normal entry point through to its state change or response. Read the relevant phase BRD when the change affects product behavior.
- For a bug, reproduce the failure and add a regression test. For a refactor, identify the behavior callers depend on and verify it before and after the change. Cover contracts, errors, and side effects.
- Keep rules with their owner. Reuse existing code with the same contract. Extract a module or helper when it names a real responsibility or puts a shared rule in one place.

## Work within the existing architecture

- **Client.** Follow the React and TypeScript patterns in `client/src/features`, `client/src/data`, and `client/src/shared`. Keep interaction-driven writes in event handlers and derive view state from the shared snapshots where appropriate. The workspace repositories currently store data in memory and date helpers use the browser's local date. Treat persistence and account time-zone changes as explicit product changes. For UI work, inspect existing components and the configured UI MCP before creating components. Verify keyboard behavior and relevant UI states.
- **API.** Start at `server/src/app.py` and the relevant router. Keep HTTP handling and Pydantic contracts at the boundary. Reuse the app's database and settings dependencies. Use synchronous routes or controlled thread offloading for blocking SQL, password hashing, and other synchronous work.
- **Data.** Read the Alembic migrations before changing queries or schema. Follow the existing SQLAlchemy Core pattern with bound parameters. Enforce account ownership in each workspace read and write. Keep related writes in one transaction and use database constraints for invariants that must hold across concurrent requests.
- **Auth.** Trace origin validation, session-cookie behavior, and the stored token digest together. Password reset and login coordinate through the account row lock. Preserve that transaction boundary when touching either flow. Keep request secrets out of responses, logs, and test output.
- **Integration.** Check both sides of any API contract change, including failure responses. Keep unsaved UI input available after a failed request and show success only after the intended write succeeds.

## Verify the diff

Use the commands in [verification](references/verification.md) for the affected area. Every changed FastAPI endpoint needs meaningful pytest coverage. Assert status, response fields, and persisted effects where relevant. For authorization and failed writes, verify the denied operation leaves data in the expected state.

Review the final diff for caller compatibility, authorization, transaction boundaries, and avoidable complexity. Report the checks that ran, their results, and any behavior still unverified.
