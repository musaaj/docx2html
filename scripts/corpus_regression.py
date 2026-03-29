from __future__ import annotations

import argparse
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from docx2html import convert_docx
from docx2html.errors import InvalidDocxError


BODY_RE = re.compile(r"<body[^>]*>(.*)</body>", re.IGNORECASE | re.DOTALL)


@dataclass(slots=True)
class FileReport:
    path: Path
    html_path: Path
    converted: bool
    body_matches_html: bool | None = None
    warnings: list[str] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)
    error: str | None = None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run corpus regression checks for sibling DOCX/HTML files.",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default="test_docx",
        help="Directory containing .docx files and optional sibling .html files.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="Optional path to write a Markdown report.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when conversion failures, HTML mismatches, or anomalies are found.",
    )
    args = parser.parse_args()

    target_dir = Path(args.target).resolve()
    reports = run_corpus_regression(target_dir)
    report_text = render_report(target_dir, reports)

    print(report_text)
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report_text, encoding="utf-8")

    if not args.strict:
        return 0

    has_failures = any(not report.converted for report in reports)
    has_mismatches = any(report.body_matches_html is False for report in reports)
    has_anomalies = any(report.anomalies for report in reports)
    return 1 if has_failures or has_mismatches or has_anomalies else 0


def run_corpus_regression(target_dir: Path) -> list[FileReport]:
    reports: list[FileReport] = []
    for path in sorted(target_dir.glob("*.docx"), key=lambda item: item.name.lower()):
        html_path = path.with_suffix(".html")
        try:
            result = convert_docx(path)
        except InvalidDocxError as exc:
            reports.append(
                FileReport(
                    path=path,
                    html_path=html_path,
                    converted=False,
                    error=str(exc),
                )
            )
            continue

        body_matches_html: bool | None = None
        if html_path.exists():
            existing_html = html_path.read_text(encoding="utf-8")
            body_matches_html = _extract_body(existing_html).strip() == result.html.strip()

        reports.append(
            FileReport(
                path=path,
                html_path=html_path,
                converted=True,
                body_matches_html=body_matches_html,
                warnings=result.warnings,
                anomalies=_find_anomalies(result.html, result.warnings),
            )
        )
    return reports


def render_report(target_dir: Path, reports: list[FileReport]) -> str:
    total = len(reports)
    converted = sum(1 for report in reports if report.converted)
    failed = total - converted
    compared = sum(1 for report in reports if report.body_matches_html is not None)
    matches = sum(1 for report in reports if report.body_matches_html is True)
    mismatches = sum(1 for report in reports if report.body_matches_html is False)
    warning_counts = Counter(
        warning
        for report in reports
        for warning in report.warnings
    )
    anomaly_counts = Counter(
        anomaly
        for report in reports
        for anomaly in report.anomalies
    )

    lines = [
        "# Corpus Regression Report",
        "",
        f"Target: `{target_dir}`",
        "",
        "## Summary",
        "",
        f"- total `.docx` files: `{total}`",
        f"- converted successfully: `{converted}`",
        f"- conversion failures: `{failed}`",
        f"- sibling `.html` compared: `{compared}`",
        f"- body matches sibling `.html`: `{matches}`",
        f"- body mismatches sibling `.html`: `{mismatches}`",
    ]

    if warning_counts:
        lines.extend(
            [
                "",
                "## Warning Counts",
                "",
                *[f"- `{warning}`: `{count}`" for warning, count in sorted(warning_counts.items())],
            ]
        )

    if anomaly_counts:
        lines.extend(
            [
                "",
                "## Anomaly Counts",
                "",
                *[f"- `{anomaly}`: `{count}`" for anomaly, count in sorted(anomaly_counts.items())],
            ]
        )

    issue_reports = [
        report
        for report in reports
        if (
            not report.converted
            or report.body_matches_html is False
            or report.warnings
            or report.anomalies
        )
    ]
    if issue_reports:
        lines.extend(["", "## Files With Issues", ""])
        for report in issue_reports:
            lines.append(f"### `{report.path.name}`")
            lines.append("")
            if not report.converted:
                lines.append(f"- conversion: failed")
                lines.append(f"- error: `{report.error}`")
                lines.append("")
                continue
            if report.body_matches_html is False:
                lines.append("- sibling `.html` body: mismatch")
            if report.body_matches_html is None:
                lines.append("- sibling `.html` body: missing")
            if report.warnings:
                lines.append(f"- warnings: {', '.join(f'`{warning}`' for warning in report.warnings)}")
            if report.anomalies:
                lines.append(f"- anomalies: {', '.join(f'`{anomaly}`' for anomaly in report.anomalies)}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _extract_body(html: str) -> str:
    match = BODY_RE.search(html)
    if match is None:
        return html
    return match.group(1)


def _find_anomalies(html: str, warnings: list[str]) -> list[str]:
    anomalies: list[str] = []

    if "<p></p>" in html:
        anomalies.append("empty_paragraph")
    if "<li></li>" in html:
        anomalies.append("empty_list_item")
    if '<img src="">' in html:
        anomalies.append("empty_image_src")
    if any(warning.startswith("unsupported_omml:") for warning in warnings):
        anomalies.append("unsupported_omml")
    if html.count(r"\left") != html.count(r"\right"):
        anomalies.append("unbalanced_delimiters")

    return anomalies


if __name__ == "__main__":
    raise SystemExit(main())
