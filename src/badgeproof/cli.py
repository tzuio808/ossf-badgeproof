"""Command-line entry point for BadgeProof."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlencode, urlsplit

from . import __version__
from .catalog import CATALOG_SOURCE, CATALOG_VERSION, all_rules, rules_for_level

MAX_INPUT_BYTES = 1_000_000
MAX_EVIDENCE_URLS = 64
VALID_STATUSES = {"met": "Met", "unmet": "Unmet", "n/a": "N/A", "?": "?"}
SHA_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


class InputError(ValueError):
    """Raised when an input file cannot be safely interpreted."""


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise InputError(f"non-standard JSON constant is not allowed: {value}")


def load_proposals(path: Path) -> dict[str, object]:
    """Read a bounded UTF-8 JSON object and reject duplicate keys."""
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise InputError("proposal file exceeds the 1 MB safety limit")
    try:
        data = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_json_constant,
        )
    except UnicodeDecodeError as exc:
        raise InputError("proposal file is not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    except RecursionError as exc:
        raise InputError("JSON nesting exceeds the parser safety limit") from exc
    if not isinstance(data, dict):
        raise InputError("proposal document must be a JSON object")
    return data


def _urls(text: str) -> list[str]:
    found: list[str] = []
    for match in URL_RE.finditer(text):
        token = match.group(0).rstrip(".,;:!?)]}")
        if token and token not in found:
            found.append(token)
        if len(found) > MAX_EVIDENCE_URLS:
            break
    return found


def _evidence_findings(url: str, field: str, repo_url: str | None) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    def add(code: str, severity: str, message: str) -> None:
        findings.append({"code": code, "severity": severity, "field": field, "message": message})

    try:
        parsed = urlsplit(url)
    except ValueError:
        add("EVIDENCE_URL_INVALID", "error", "Evidence URL is malformed.")
        return findings
    if parsed.scheme != "https" or parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        if parsed.scheme != "https" or not parsed.netloc:
            add("EVIDENCE_URL_NOT_HTTPS", "warning", "Evidence links should use HTTPS.")
        else:
            add("EVIDENCE_EXTERNAL_UNVERIFIED", "info", "External evidence was not fetched; its contents remain unverified.")
        return findings

    try:
        parts = [unquote(part, errors="strict") for part in parsed.path.lstrip("/").split("/")]
    except UnicodeDecodeError:
        add("EVIDENCE_URL_INVALID", "error", "Evidence URL contains invalid percent-encoded UTF-8.")
        return findings
    if len(parts) < 5 or parts[2] != "blob":
        add("EVIDENCE_NOT_FILE_LINK", "warning", "GitHub evidence should link to a file via /blob/<ref>/<path>.")
        return findings

    path_parts = parts[4:]
    if not path_parts or any(
        part in {"", ".", ".."} or "/" in part or "\\" in part or "\x00" in part or ":" in part
        for part in path_parts
    ):
        add("EVIDENCE_PATH_UNSAFE", "error", "Evidence path contains traversal or platform-specific components.")
        return findings
    if not SHA_RE.fullmatch(parts[3]):
        add("EVIDENCE_MUTABLE_REF", "warning", "Evidence uses a moving branch or tag instead of a commit SHA.")

    if repo_url:
        try:
            repository = urlsplit(repo_url)
            same_host = (repository.hostname or "").lower() == (parsed.hostname or "").lower()
            repository_parts = repository.path.strip("/").removesuffix(".git").split("/")
            same_repo = (
                same_host
                and len(repository_parts) >= 2
                and [part.lower() for part in repository_parts[:2]] == [part.lower() for part in parts[:2]]
            )
            if not same_repo:
                add("EVIDENCE_REPO_NOT_LOCAL", "info", "Evidence points to a different repository and was not checked locally.")
        except ValueError:
            add("REPOSITORY_URL_INVALID", "warning", "The supplied repository URL could not be parsed.")

    if parsed.fragment and not re.fullmatch(r"L\d+(?:-L\d+)?", parsed.fragment):
        add("EVIDENCE_ANCHOR_UNKNOWN", "warning", "The GitHub line anchor format is not recognized.")
    return findings


def validate(
    data: dict[str, object],
    *,
    section: str,
    repo_url: str | None = None,
    strict: bool = False,
) -> list[dict[str, str]]:
    """Validate criterion fields, status values, explanations and evidence URL syntax."""
    rules = rules_for_level(section)
    complete = all_rules()
    findings: list[dict[str, str]] = []
    statuses: dict[str, str] = {}
    justifications: dict[str, str] = {}

    def add(code: str, severity: str, field: str, message: str) -> None:
        findings.append({"code": code, "severity": severity, "field": field, "message": message})

    for key, value in data.items():
        if key.endswith("_status"):
            field = key[:-7]
            if field not in complete:
                add("UNKNOWN_CRITERION", "error", field, f"Unknown OSPS field: {field}.")
                continue
            if field not in rules:
                add("CRITERION_OUTSIDE_SECTION", "error", field, f"{field} belongs to {complete[field]['level']}.")
                continue
            if not isinstance(value, str):
                add("STATUS_NOT_STRING", "error", field, "Status must be a string.")
                continue
            normalized = value.strip().lower()
            if normalized not in VALID_STATUSES:
                add("INVALID_STATUS", "error", field, "Allowed statuses are Met, Unmet, N/A and ?.")
                continue
            statuses[field] = normalized
            if value.strip() != VALID_STATUSES[normalized]:
                add("STATUS_NONCANONICAL_CASE", "warning", field, f"Use canonical spelling: {VALID_STATUSES[normalized]}.")
        elif key.endswith("_justification"):
            field = key[:-14]
            if field not in complete:
                add("UNKNOWN_CRITERION", "error", field, f"Unknown OSPS field: {field}.")
                continue
            if field not in rules:
                add("CRITERION_OUTSIDE_SECTION", "error", field, f"{field} belongs to {complete[field]['level']}.")
                continue
            if not isinstance(value, str):
                add("JUSTIFICATION_NOT_STRING", "error", field, "Justification must be a string.")
                continue
            justifications[field] = value.strip()
        else:
            add("UNKNOWN_TOP_LEVEL_FIELD", "error", "", f"Unexpected top-level key: {key}.")

    for field, status in statuses.items():
        explanation = justifications.get(field, "")
        if status in {"met", "unmet", "n/a"} and not explanation:
            add("JUSTIFICATION_MISSING", "warning", field, f"{VALID_STATUSES[status]} needs a project-specific explanation.")
            continue
        if status == "?":
            if explanation:
                add("UNKNOWN_STATUS_IGNORED", "info", field, "The service ignores '?' proposals and their justifications.")
            continue

        urls = _urls(explanation)
        if status == "met" and not urls:
            add("EVIDENCE_URL_RECOMMENDED", "warning", field, "Add a link to project-specific evidence for review.")
        for evidence_url in urls[:MAX_EVIDENCE_URLS]:
            findings.extend(_evidence_findings(evidence_url, field, repo_url))
        if len(urls) > MAX_EVIDENCE_URLS:
            add("EVIDENCE_URL_LIMIT_EXCEEDED", "error", field, "At most 64 evidence URLs are checked per proposal.")

    for field in justifications.keys() - statuses.keys():
        add("ORPHAN_JUSTIFICATION", "warning", field, "Justification has no matching status field.")

    if strict:
        for finding in findings:
            if finding["severity"] == "warning":
                finding["severity"] = "error"
    return findings


def report(findings: list[dict[str, str]], section: str, target: Path) -> dict[str, object]:
    counts = {level: sum(item["severity"] == level for item in findings) for level in ("error", "warning", "info")}
    return {
        "tool": {"name": "BadgeProof", "version": __version__},
        "catalog": {"name": "OpenSSF OSPS Baseline", "version": CATALOG_VERSION, "url": CATALOG_SOURCE},
        "target": target.name,
        "section": section,
        "summary": {**counts, "total": len(findings), "passed": counts["error"] == 0},
        "findings": findings,
    }


def render_sarif(document: dict[str, object]) -> str:
    rules: dict[str, dict[str, object]] = {}
    results: list[dict[str, object]] = []
    for finding in document["findings"]:
        code = finding["code"]
        rules.setdefault(code, {"id": code, "shortDescription": {"text": code.replace("_", " ").title()}})
        results.append(
            {
                "ruleId": code,
                "level": {"error": "error", "warning": "warning", "info": "note"}[finding["severity"]],
                "message": {"text": finding["message"]},
                "properties": {"criterion": finding.get("field", "")},
            }
        )
    payload = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "BadgeProof",
                        "version": __version__,
                        "rules": list(rules.values()),
                    }
                },
                "results": results,
            }
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def make_proposal_url(data: dict[str, object], repo_url: str, section: str) -> str:
    parsed = urlsplit(repo_url)
    repo_parts = parsed.path.strip("/").removesuffix(".git").split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or len(repo_parts) != 2
        or any(part in {"", ".", ".."} for part in repo_parts)
    ):
        raise ValueError("repo URL must be a plain public HTTPS GitHub repository URL")

    safe_repo_url = f"https://github.com/{repo_parts[0]}/{repo_parts[1]}"
    params: list[tuple[str, str]] = [("as", "edit"), ("section", section), ("url", safe_repo_url)]
    rules = rules_for_level(section)
    for key, value in sorted(data.items()):
        if not isinstance(value, str):
            continue
        if key.endswith("_status") and key[:-7] in rules and value.strip().lower() in VALID_STATUSES:
            status = VALID_STATUSES[value.strip().lower()]
            if status != "?":
                params.append((key, status))
        elif key.endswith("_justification") and key[:-14] in rules:
            status = data.get(key[:-14] + "_status")
            if status is None or (
                isinstance(status, str) and status.strip().lower() in {"met", "unmet", "n/a"}
            ):
                params.append((key, value))
    return "https://www.bestpractices.dev/en/projects?" + urlencode(params)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="badgeproof",
        description="Evidence-aware linter for OpenSSF Best Practices proposals.",
    )
    parser.add_argument("--version", action="version", version=f"badgeproof {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate a proposal file")
    check.add_argument("file", nargs="?", type=Path, default=Path(".bestpractices.json"))
    check.add_argument("--section", choices=("baseline-1", "baseline-2", "baseline-3"), default="baseline-1")
    check.add_argument("--repo-url")
    check.add_argument("--strict", action="store_true")
    check.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    check.add_argument("--output", type=Path)

    catalog = sub.add_parser("catalog", help="list supported OSPS fields")
    catalog.add_argument("--section", choices=("baseline-1", "baseline-2", "baseline-3"), default="baseline-1")

    explain = sub.add_parser("explain", help="show a criterion identifier")
    explain.add_argument("criterion")

    propose = sub.add_parser("proposal-url", help="create a human-review URL")
    propose.add_argument("file", nargs="?", type=Path, default=Path(".bestpractices.json"))
    propose.add_argument("--section", choices=("baseline-1", "baseline-2", "baseline-3"), default="baseline-1")
    propose.add_argument("--repo-url", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "catalog":
        rules = rules_for_level(args.section)
        print(f"OSPS Baseline {CATALOG_VERSION} — {args.section}: {len(rules)} fields")
        for key, item in sorted(rules.items()):
            print(f"{item['original_id']:18} {key}")
        return 0
    if args.command == "explain":
        key = args.criterion.lower().replace("-", "_").replace(".", "_")
        rule = all_rules().get(key)
        if rule is None:
            print(f"Unknown criterion: {args.criterion}", file=sys.stderr)
            return 1
        print(f"{rule['original_id']} — {rule['level']}")
        print(f"Source: {CATALOG_SOURCE}")
        return 0

    try:
        data = load_proposals(args.file)
    except InputError as exc:
        print(f"badgeproof: {exc}", file=sys.stderr)
        return 2

    if args.command == "proposal-url":
        try:
            print(make_proposal_url(data, args.repo_url, args.section))
            return 0
        except ValueError as exc:
            print(f"badgeproof: {exc}", file=sys.stderr)
            return 2

    findings = validate(data, section=args.section, repo_url=args.repo_url, strict=args.strict)
    document = report(findings, args.section, args.file)
    if args.format == "json":
        output = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    elif args.format == "sarif":
        output = render_sarif(document)
    else:
        summary = document["summary"]
        output = (
            f"BadgeProof {__version__} — {args.section}\n"
            f"{summary['error']} error(s), {summary['warning']} warning(s), {summary['info']} info\n"
        )
        for item in findings:
            output += f"{item['severity'].upper():7} {item['code']} [{item['field']}]: {item['message']}\n"
        output += "\nA clean report validates proposal structure, not the truth of a compliance claim.\n"

    if args.output:
        try:
            args.output.write_text(output, encoding="utf-8")
        except OSError as exc:
            print(f"badgeproof: cannot write report: {exc}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(output)
    return 1 if any(item["severity"] == "error" for item in findings) else 0
