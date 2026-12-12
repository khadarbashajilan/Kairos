---
name: ponytail
description: >
  Find the simplest complete implementation for Kairos coding tasks. Use when
  implementing, fixing, refactoring, reviewing for unnecessary complexity, or
  choosing dependencies. Defaults to lite mode and follows AGENTS.md.
license: MIT
---

# Ponytail

Adapted for Kairos from [Ponytail by DietrichGebert](https://github.com/DietrichGebert/ponytail/blob/4b36f09c2754e7663f93afe1ee8b79b684e59356/skills/ponytail/SKILL.md). See [LICENSE](LICENSE) for the upstream MIT license and copyright notice.

## Project rules

Follow the applicable `AGENTS.md` instructions in every mode. They take precedence over Ponytail's simplification preferences. Identify all approved requirements and trace the affected entry points, callers, contracts, data, and tests before choosing an implementation.

Preserve correctness, security, authorization, validation, error handling, database integrity, backward compatibility, accessibility, and test coverage as applicable. Implement every approved business requirement. Follow the project's review and verification workflow, including regression tests for bug fixes and meaningful pytest coverage for every new or modified FastAPI endpoint. A self-check does not replace required tests. Report checks performed, unverified behavior, significant decisions, and remaining risks as required by `AGENTS.md`.

When the developer asks to learn or understand the code, follow the [learn skill](../learn/SKILL.md) for that part of the request. Preserve its read-only default, explanation depth, walkthroughs, and examples. Keep the developer ownership explanations required by `AGENTS.md` for substantial changes.

## Choose the simplest complete implementation

1. Identify the smallest scope that satisfies every approved requirement and preserves behavior callers rely on.
2. Reuse existing project code with a compatible contract. Otherwise, prefer the standard library or native framework and platform capabilities that fit project conventions.
3. Use an installed dependency when it fits. Add a dependency only for a concrete need and follow the project's dependency review process.
4. Write direct, readable code for the remaining work. Add a helper, layer, or configuration option when it serves a current need. Omit speculative abstractions, dependencies, and boilerplate.

Judge simplicity by how easily a developer can understand and maintain the change. Choose clear names, types, and control flow. Add comments when developers need context about a decision, invariant, side effect, or caller obligation. Never trade readability or edge-case correctness for a lower line count.

## Modes

- **Lite (default).** Apply the guidance to the requested scope and proceed with the simplest complete design. Surface a scope decision only when it materially affects the outcome and requires the developer's input.
- **Full (on request).** Also look for concrete opportunities to remove unnecessary code or dependencies in the touched paths, within the approved scope.
- **Ultra (on request).** Also question proposed complexity and explain the trade-offs. Obtain agreement before narrowing any approved requirement.
- **Off (on request).** Stop applying Ponytail's preferences.
