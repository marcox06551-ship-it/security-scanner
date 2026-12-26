"""Scan report summarisation helpers (no fabrication, counts stored results only)."""

from typing import Any


def summarize_scan(report: dict[str, Any]) -> dict[str, Any]:
    """Summarise a stored scan report into counts for future reporting/exports.

    Returns only data present in the report. Missing fields yield zeros.
    """
    headers = report.get("headers") or {}
    checks = headers.get("checks") or []
    passed = sum(1 for check in checks if check.get("status") == "PASS")
    recommendations = report.get("recommendations") or []
    return {
        "hostname": report.get("hostname"),
        "security_score": report.get("security_score"),
        "rating": report.get("rating"),
        "headers_passed": passed,
        "headers_total": len(checks),
        "finding_count": len(recommendations),
    }
