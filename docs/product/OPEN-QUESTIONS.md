# Product and domain open questions

**Status:** Unresolved discovery items; answers require user/domain-owner approval.

## Priority 0 — scope and semantics

1. Which downstream workflow consumes the result, and which actors submit, review, correct, administer and audit?
2. Which fields are mandatory, optional, or out of scope for each consumer?
3. Confirm meanings and allowed values for `system`, `type`, `model`, `capacity`, `body_number`, and `serial_number`.
4. Which national identifier label applies (`شماره ملی` / `شماره شناسه ملی`), and are these distinct concepts?
5. Is front VIN semantically identical to back chassis/identification number for supported card generations? Until confirmed, keep independent.
6. What are plate components, display format, and safe canonical representation for each relevant layout?
7. Which identifier formats/validation rules are authoritative, and which are only syntax checks?

## Priority 1 — workflow and quality

8. Who performs human review, what evidence can they see, what correction/reason is required, and how are disputes escalated?
9. Is a review interface included or provided by an integrating system?
10. What languages/scripts, card generations, capture devices and operating conditions must be supported?
11. What quality failures trigger recapture, and what cases should abstain versus enter review?
12. What numerical field/false-accept, coverage, latency and availability thresholds are acceptable? Determine after baseline measurement and risk review.
13. Is QR/barcode decoding in scope; which symbologies/formats and integrity rules are approved?

## Priority 0 — data, privacy and operations

14. Which jurisdiction(s), data controller/processor roles, lawful-use/notice/consent requirements and data-subject processes apply? Obtain qualified legal review.
15. Who may contribute samples, and what permissions cover evaluation, annotation, retention, sharing, withdrawal and potential model training?
16. Where may data be processed/stored; are external OCR providers allowed and under what terms?
17. What retention/deletion timelines apply to originals, derived crops, OCR results, review events, logs and backups?
18. Expected volume, peak concurrency, client timeouts, deployment ownership and operating budget?
19. Are tenant isolation, callbacks, deletion API, availability targets and audit access required in the first release?
20. Which reviewer actions are allowed (accept, correct, mark unreadable/not-applicable/follow-up), and may a correction change only the effective value or also a normalized candidate? Recommendation: machine raw OCR is immutable.
21. What reason codes, conflict/concurrency policy, expected-version behavior, and review/audit retention apply?
22. Does reviewer “accept” mean transcription confirmation only? It must not imply ownership, legal validity, or authenticity verification.
23. What calibration method/scope and status vocabulary should consumers receive? Until benchmarked, calibrated confidence may be null; validation stays categorical and separate.
24. What sample counts/split proportions are feasible for M1 given the number of distinct cards and desired confidence-interval precision?

## Decision rule

Do not resolve ambiguities from the two sample images or by plausible-sounding inference. Record the answer source and effective scope/version; if unresolved, represent the field as provisional and preserve uncertainty.
