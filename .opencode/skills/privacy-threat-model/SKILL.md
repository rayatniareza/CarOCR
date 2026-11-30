---
name: Privacy and Threat Modeling
description: Reviews personal-data handling, image uploads, retention, access controls, and OCR service threats.
---
# Privacy and Threat Modeling

Classify card images and extracted identifiers as sensitive project data. Minimize collection and retention. Use synthetic/redacted fixtures in source control. Require explicit approval before third-party processing. Redact logs and telemetry. Define access controls, encryption in transit/at rest, deletion workflows, backup expiry, audit access, and incident handling.

Threat-model untrusted image uploads, parser/model resource exhaustion, content-type spoofing, malformed files, oversized payloads, unauthorized access, insecure temporary storage, data leakage through logs, and model-provider retention. State assumptions and unresolved jurisdictional/legal requirements; do not present legal conclusions.
