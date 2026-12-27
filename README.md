# JAVA1KIND API Contract Gate

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Proprietary source snapshot

This repository contains proprietary JAVA1KIND™ source code created by Devin B. Royal. Publication of this source does not grant a licence to use, copy, modify, distribute, or create derivative works, except where a separate licence file in this repository expressly grants those rights.

Repository visibility at publication: **public**.

### Included source components

- `.` — source component `github-marketplace-campaign/actions/api-contract-gate` (17 files)

Runtime state, credentials, private keys, environment files, dependency directories, databases, logs, backups, and generated build caches were excluded from this snapshot.

---

## Project README

# JAVA1KIND API Contract Gate

**Catch API design drift in the pull request — scored, deterministic, offline.**

A GitHub Action that runs deterministic design checks over an OpenAPI 3.x
spec and scores it 0–100: operationId presence and uniqueness, responses
(including error responses), security schemes applied to mutating
operations, versioned kebab-case paths, RFC 9457 problem-details errors,
`Idempotency-Key` on POST, rate-limit documentation, and descriptions.

Part of the JAVA1KIND™ enterprise technology ecosystem —
[java1kind.xyz](https://java1kind.xyz). This Action is free. Enterprise
evaluation, licensing, and support pathways are at java1kind.xyz.

> Status: release candidate v1.0.0-rc.1. Not yet published to GitHub
> Marketplace. Licensed under Apache-2.0 (approved 2026-12-27; see `LICENSE` and `NOTICE`). Publisher repository pending JAVA1KIND organization creation.

## JSON spec required

The spec must be **JSON**. YAML users convert first (for example with
`python3 -c` + PyYAML in your own workflow, or your spec tooling's export).
This keeps the Action standard-library only: no third-party dependencies,
no account, no token, no network calls.

## Installation & usage

```yaml
name: API contract
on: [pull_request]
permissions:
  contents: read
jobs:
  contract:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <publisher>/java1kind-api-contract-gate@v1
        with:
          spec-path: openapi.json
          min-score: "80"
          fail-on-error: "true"
```

`<publisher>` is finalized at Marketplace publication (JAVA1KIND
organization decision pending).

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `spec-path` | yes | — | OpenAPI 3.x spec, JSON |
| `min-score` | no | `"80"` | Minimum passing score, 0–100 |
| `fail-on-error` | no | `"true"` | Fail on any error-severity finding |
| `report-output` | no | `api-contract-report.json` | JSON report path |

## Outputs

`result` (pass/fail), `score`, `error-count`, `warning-count`, `report-path`.
Findings also appear in the job summary.

## Scoring

Weights: OpenAPI version 10, info 10, paths 10, operationId 10, responses
12, security 12, versioned paths 6, RFC 9457 problem details 8,
idempotency 8, rate limits 6, kebab-case 4, descriptions 4. Per-operation
checks deduct proportionally, so the same spec always scores the same.

## Permissions & security

Only `contents: read` (for your checkout step). The Action reads one spec
file, writes one JSON report, and makes no network calls. See `SECURITY.md`.

## Local test

No Docker required:

```bash
python3 -m unittest discover -s tests -v
python3 src/contract_gate.py --workspace . \
  --spec-path tests/fixtures/good.json --min-score 80 --fail-on-error
```

## Lineage & honest limits

Built fresh from the validation checks in the public APIF workspace
(apif.java1kind.xyz). It is **not** the proprietary API-FACTORY/APIF engine
(IP NOT_CLEARED, stays closed), not a runtime gateway, and carries no
certification. Checks are deterministic design heuristics over the spec
document — they do not execute your API, validate payloads against a live
service, or replace contract/integration testing.

## Support & enterprise

- Website: https://java1kind.xyz
- Portfolio: https://java1kind.org
- Enterprise evaluation, licensing, OEM and support inquiries: via
  java1kind.xyz (inquiry pathway to be linked at publication).

Copyright © 2026 Devin B. Royal. All Rights Reserved.

---

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.
