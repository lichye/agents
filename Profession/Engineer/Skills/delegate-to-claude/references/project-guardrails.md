# Project delegation guardrails

## Tool discovery

Check the project's documented toolchain and any private local tool inventory before concluding that a tool is unavailable.

## Evidence boundaries

- Distinguish a smoke baseline, an integration case, and a proof of the full contract. State exactly which obligations were verified.
- Treat archived results as historical unless the task explicitly reopens them.
- Prefer wrappers and existing shims to edits to upstream design files unless the task requires an upstream change.

Good bounded tasks include one wrapper mapping, a smoke script, a failing check, or one proof obligation. Keep benchmark expansion, broad refactoring, and manuscript changes in separate tasks.

## Review example

Suppose a worker verifies a bus request but omits a required flag. Keep the flag as a separate obligation. Assert it in the cycle where the source contract makes it observable; claim behavior during stalls only if it was verified there. Report any scope limit instead of silently dropping the property.
