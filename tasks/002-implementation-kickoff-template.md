# Task 002 — Implementation kickoff (template; do not run before approval)

Run only after the user explicitly approves Task 001's discovery report and architecture baseline.

## Preconditions
- Read the approved discovery report and all accepted ADRs.
- Confirm the selected stack, hosting, storage, authentication, retention and OCR engine.
- Convert open questions into decisions or explicit deferred items.
- Define milestone scope, acceptance criteria and rollback plan.

## Execution
1. Implement the smallest vertical slice: upload one side, validate image, run selected OCR adapter, return field candidates with provenance.
2. Add paired front/back processing and cross-side checks.
3. Add human-review contract/workflow.
4. Add evaluation harness and redacted regression fixtures.
5. Add operational controls, security tests and observability.

## Rules
- Work in small reviewable milestones.
- Tests and acceptance criteria precede implementation.
- Do not silently expand scope or change approved architecture.
- Escalate material changes to security, cost, architecture or expected outcomes.
- Do not use original sample identifiers in committed tests.
- Report actual verification results.
