# ADR-0001: Discovery-first project baseline

- Status: Proposed
- Date: 2026-11-29

## Context
The project has two sample images of the front and back of one Iranian vehicle card. The samples reveal field labels and layout clues but do not represent all card versions or capture conditions.

## Decision
Start with a documentation-only discovery phase. Do not implement application code, database, APIs or production OCR before the user approves product scope, architecture, stack and evaluation plan.

Keep OCR engine, hosting model, storage, API sync/async behavior and UI scope open until evidence and requirements are collected.

## Consequences
- Reduces premature technical commitment.
- Requires an explicit approval checkpoint.
- Initial output is a discovery report, field catalog, architecture proposal, security baseline and measurable evaluation plan.
