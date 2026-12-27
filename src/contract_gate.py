# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""JAVA1KIND API Contract Gate.

Deterministic OpenAPI 3.x design checks for CI, scored 0-100:
version/info/paths, operationId presence+uniqueness, responses incl. error
responses, security schemes applied to mutating operations, versioned and
kebab-case paths, RFC 9457 problem-details schema, Idempotency-Key on POST,
rate-limit documentation, and operation descriptions.

Input must be JSON. YAML specs must be converted to JSON first (keeps this
Action standard-library only). No network access, no token, no telemetry.
Lineage: the public APIF workspace validation slice only. This is not the
proprietary API-FACTORY/APIF engine (IP NOT_CLEARED), not a runtime
gateway, and carries no certification.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

VERSION = "1.0.0-rc.1"
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "options", "head", "trace")
MUTATING = ("post", "put", "patch", "delete")
VERSIONED_RE = re.compile(r"(^|/)v\d+(/|$)")
KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Report:
    def __init__(self) -> None:
        self.findings: list[dict[str, str]] = []
        self.deductions: dict[str, float] = {}

    def add(self, check: str, severity: str, message: str, location: str = "") -> None:
        self.findings.append(
            {"check": check, "severity": severity, "message": message, "location": location}
        )

    def deduct(self, check: str, points: float) -> None:
        self.deductions[check] = round(self.deductions.get(check, 0.0) + points, 4)

    @property
    def score(self) -> int:
        return max(0, min(100, round(100 - sum(self.deductions.values()))))

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f["severity"] == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for f in self.findings if f["severity"] == "warning")


def operations(spec: dict) -> list[tuple[str, str, dict, dict]]:
    """Return (path, method, operation, path_item) tuples, sorted."""
    result = []
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return result
    for path in sorted(paths):
        item = paths[path]
        if not isinstance(item, dict):
            continue
        for method in HTTP_METHODS:
            operation = item.get(method)
            if isinstance(operation, dict):
                result.append((path, method, operation, item))
    return result


def check_spec(spec: dict) -> Report:
    report = Report()
    ops = operations(spec)
    total_ops = max(len(ops), 1)

    # openapi version (10)
    version = str(spec.get("openapi", ""))
    if not re.match(r"^3\.\d+(\.\d+)?$", version):
        report.add("openapi-version", "error",
                   f"openapi field must declare a 3.x version, found: {version or 'missing'}")
        report.deduct("openapi-version", 10)

    # info title/version (5 + 5)
    info = spec.get("info") if isinstance(spec.get("info"), dict) else {}
    if not info.get("title"):
        report.add("info", "error", "info.title is missing", "info")
        report.deduct("info", 5)
    if not info.get("version"):
        report.add("info", "error", "info.version is missing", "info")
        report.deduct("info", 5)

    # paths present (10)
    paths = spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        report.add("paths-present", "error", "paths object is missing or empty", "paths")
        report.deduct("paths-present", 10)
        paths = {}
    elif not ops:
        report.add("paths-present", "error", "no operations defined under paths", "paths")
        report.deduct("paths-present", 10)

    # operationId present + unique (10)
    seen: dict[str, str] = {}
    missing_ids = 0
    duplicate_ids = 0
    for path, method, operation, _ in ops:
        location = f"{method.upper()} {path}"
        operation_id = operation.get("operationId")
        if not operation_id:
            missing_ids += 1
            report.add("operation-id", "warning", "operationId is missing", location)
        elif operation_id in seen:
            duplicate_ids += 1
            report.add("operation-id", "error",
                       f"duplicate operationId '{operation_id}' (first at {seen[operation_id]})",
                       location)
        else:
            seen[str(operation_id)] = location
    if ops:
        report.deduct("operation-id", 10 * (missing_ids + duplicate_ids) / total_ops)

    # responses defined incl. error response (12)
    response_failures = 0.0
    for path, method, operation, _ in ops:
        location = f"{method.upper()} {path}"
        responses = operation.get("responses")
        if not isinstance(responses, dict) or not responses:
            response_failures += 1
            report.add("responses", "error", "responses are not defined", location)
            continue
        codes = [str(code) for code in responses]
        if not any(code.startswith("2") or code == "default" for code in codes):
            response_failures += 0.5
            report.add("responses", "warning", "no success (2xx) response defined", location)
        if not any(code[0] in "45" or code == "default" for code in codes if code):
            response_failures += 0.5
            report.add("responses", "warning", "no error (4xx/5xx) response defined", location)
    if ops:
        report.deduct("responses", 12 * min(response_failures, total_ops) / total_ops)

    # security scheme defined + applied to mutating ops (12)
    components = spec.get("components") if isinstance(spec.get("components"), dict) else {}
    schemes = components.get("securitySchemes")
    mutating = [(p, m, o) for p, m, o, _ in ops if m in MUTATING]
    if not isinstance(schemes, dict) or not schemes:
        report.add("security", "warning", "no components.securitySchemes defined", "components")
        report.deduct("security", 6)
    if mutating:
        global_security = spec.get("security")
        unsecured = 0
        for path, method, operation in mutating:
            if not operation.get("security") and not global_security:
                unsecured += 1
                report.add("security", "error",
                           "mutating operation has no security requirement",
                           f"{method.upper()} {path}")
        report.deduct("security", 6 * unsecured / len(mutating))

    # versioned paths (6) and kebab-case paths (4)
    if paths:
        unversioned = [p for p in paths if not VERSIONED_RE.search(p)]
        for path in sorted(unversioned):
            report.add("versioned-paths", "warning", "path is not versioned (e.g. /v1/...)", path)
        report.deduct("versioned-paths", 6 * len(unversioned) / len(paths))

        bad_segments = 0
        total_segments = 0
        for path in paths:
            for segment in path.split("/"):
                if not segment or segment.startswith("{"):
                    continue
                total_segments += 1
                if not KEBAB_RE.match(segment):
                    bad_segments += 1
                    report.add("kebab-case-paths", "warning",
                               f"path segment is not kebab-case: {segment}", path)
        if total_segments:
            report.deduct("kebab-case-paths", 4 * bad_segments / total_segments)

    # RFC 9457 problem-details schema (8)
    schemas = components.get("schemas") if isinstance(components.get("schemas"), dict) else {}
    has_problem = False
    for name, schema in schemas.items():
        if "problem" in str(name).lower():
            has_problem = True
        if isinstance(schema, dict):
            properties = schema.get("properties")
            if isinstance(properties, dict) and {"type", "title", "status"} <= set(properties):
                has_problem = True
    if not has_problem:
        report.add("problem-details", "warning",
                   "no RFC 9457 problem-details schema found in components.schemas",
                   "components.schemas")
        report.deduct("problem-details", 8)

    # Idempotency-Key on POST (8)
    posts = [(p, o, item) for p, m, o, item in ops if m == "post"]
    if posts:
        missing = 0
        for path, operation, item in posts:
            parameters = list(operation.get("parameters") or []) + list(item.get("parameters") or [])
            found = False
            for parameter in parameters:
                if not isinstance(parameter, dict):
                    continue
                if str(parameter.get("name", "")).lower() == "idempotency-key":
                    found = True
                if "idempotency" in str(parameter.get("$ref", "")).lower():
                    found = True
            if not found:
                missing += 1
                report.add("idempotency-key", "warning",
                           "POST operation does not declare an Idempotency-Key header",
                           f"POST {path}")
        report.deduct("idempotency-key", 8 * missing / len(posts))

    # rate-limit documentation (6)
    serialized = json.dumps(spec).lower()
    if "ratelimit" not in serialized and '"429"' not in serialized:
        report.add("rate-limit", "warning",
                   "no rate-limit headers or 429 response documented")
        report.deduct("rate-limit", 6)

    # descriptions present (4)
    if ops:
        missing_desc = 0
        for path, method, operation, _ in ops:
            if not operation.get("description") and not operation.get("summary"):
                missing_desc += 1
                report.add("descriptions", "warning",
                           "operation has no summary or description",
                           f"{method.upper()} {path}")
        report.deduct("descriptions", 4 * missing_desc / total_ops)

    return report


def write_outputs(report_data: dict, summary: str) -> None:
    print(summary)
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as handle:
            handle.write(summary)
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as handle:
            handle.write(f"result={report_data['result']}\n")
            handle.write(f"score={report_data['score']}\n")
            handle.write(f"error-count={report_data['error_count']}\n")
            handle.write(f"warning-count={report_data['warning_count']}\n")
            handle.write(f"report-path={report_data['report_path']}\n")


def run(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    if not 0 <= args.min_score <= 100:
        print("::error::min-score must be between 0 and 100")
        return 2

    spec_path = (workspace / args.spec_path).resolve()
    fatal = ""
    spec: dict = {}
    if not spec_path.is_file():
        fatal = f"spec file not found: {args.spec_path}"
    else:
        try:
            loaded = json.loads(spec_path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                fatal = "spec root must be a JSON object (convert YAML to JSON first)"
            else:
                spec = loaded
        except (OSError, json.JSONDecodeError) as exc:
            fatal = f"spec is not readable JSON (convert YAML to JSON first): {exc}"

    if fatal:
        report = Report()
        report.add("spec-readable", "error", fatal, args.spec_path)
        report.deduct("spec-readable", 100)
    else:
        report = check_spec(spec)

    passed = not fatal and report.score >= args.min_score and not (
        args.fail_on_error and report.errors > 0
    )
    report_data = {
        "tool": "java1kind-api-contract-gate",
        "version": VERSION,
        "spec_path": args.spec_path,
        "result": "pass" if passed else "fail",
        "score": report.score,
        "min_score": args.min_score,
        "error_count": report.errors,
        "warning_count": report.warnings,
        "deductions": report.deductions,
        "findings": report.findings,
        "report_path": args.report_output,
    }
    report_path = (workspace / args.report_output).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report_data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    lines = [
        "## JAVA1KIND API Contract Gate",
        "",
        f"- Result: **{report_data['result']}**",
        f"- Score: **{report.score}/100** (minimum {args.min_score})",
        f"- Errors: {report.errors} · Warnings: {report.warnings}",
        f"- Spec: `{args.spec_path}`",
    ]
    if report.findings:
        lines += ["", "### Findings"] + [
            f"- [{f['severity']}] {f['check']}: {f['message']}"
            + (f" ({f['location']})" if f["location"] else "")
            for f in report.findings
        ]
    write_outputs(report_data, "\n".join(lines) + "\n")
    for finding in report.findings:
        if finding["severity"] == "error":
            print(f"::error::{finding['check']}: {finding['message']}")
    if fatal:
        return 2
    return 0 if passed else 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="JAVA1KIND API Contract Gate")
    parser.add_argument("--workspace", default=os.environ.get("GITHUB_WORKSPACE", "."))
    parser.add_argument("--spec-path", required=True, help="Path to OpenAPI 3.x JSON spec")
    parser.add_argument("--min-score", type=int, default=80)
    parser.add_argument("--fail-on-error", action="store_true")
    parser.add_argument("--report-output", default="api-contract-report.json")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    return run(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
