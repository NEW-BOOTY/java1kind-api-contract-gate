# Security Policy — JAVA1KIND API Contract Gate

## Design commitments

- Standard-library Python 3 only; no third-party dependencies to audit.
- Zero network calls; no telemetry; no account or token required.
- Reads one spec file inside the workflow workspace; writes one JSON report.
- Recommended workflow permission: `contents: read` only.

## Honest limits

- Design checks over the spec document only; no live API execution, no
  payload validation against a running service, no certification.
- No independent security audit has been performed on this release candidate.

## Reporting

Report suspected vulnerabilities via the contact pathway at
https://java1kind.xyz. Do not include secrets or private spec contents.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
