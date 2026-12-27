# Marketplace Listing Draft — JAVA1KIND API Contract Gate

**Status:** Draft, unpublished. Publisher/repo TBD pending JAVA1KIND
organization decision. Categories and branding confirmed in the GitHub
release UI at publish time (branding icon is Feather-only: `git-pull-request`,
colour `yellow`).

**Tagline:** Catch API design drift in the pull request — scored,
deterministic, offline.

**Short description:** Deterministic OpenAPI 3.x design checks with a 0–100
score: operationIds, responses, security, RFC 9457 errors, idempotency,
rate limits. No account, token, or network access.

**Problem:** API design standards (auth on mutations, error model,
idempotency, versioning) are usually enforced by review comments, if at
all. Hosted linters want an account and your spec uploaded.

**Capabilities (actual, RC-verified):** JSON OpenAPI 3.x input; 12 weighted
deterministic checks; score threshold + fail-on-error; JSON report, job
summary, outputs; stdlib-only Python; `contents: read`; zero egress.

**Installation:** `uses: <publisher>/java1kind-api-contract-gate@v1` with
`spec-path`, `min-score`, `fail-on-error`, `report-output` (see README).
YAML specs are converted to JSON by the user first — stated in the listing.

**Security/permissions:** `contents: read` only; no secrets, no network,
no telemetry. Honest limits: design heuristics over the document, not live
contract testing, no certification; lineage is the public APIF workspace
validation slice, proprietary engine closed (IP NOT_CLEARED).

**Support / website:** https://java1kind.xyz (product page and enterprise
inquiry pathway to be linked at publication); portfolio
https://java1kind.org.

**SEO keywords:** OpenAPI validation, API design lint, GitHub Action API
contract, RFC 9457, idempotency key, API governance CI, spec scoring.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
