from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .core import now_utc, write_json

REQUIRED_PUBLIC_PHRASES = (
    "No claim without evidence.",
    "No mutation without authority.",
    "No memory without provenance.",
)

FORBIDDEN_UNBOUNDED_PHRASES = (
    "fully autonomous",
    "self-authorizing",
    "self authorized",
    "self-authorized",
    "guaranteed safe",
    "proof of truth",
    "cannot hallucinate",
    "solves hallucination",
    "is agi",
    "achieved agi",
    "is conscious",
    "became conscious",
)

CONDITIONAL_CI_GREEN_PHRASES = (
    "ci green",
    "tests are green",
    "all checks are green",
    "wound closed",
    "release complete",
)

NEGATION_MARKERS = (
    "not ",
    "no ",
    "never ",
    "without ",
    "does not ",
    "do not ",
    "cannot claim ",
    "not claim ",
    "no claim ",
    "must not ",
    "is not ",
    "forbidden",
    "phrases such as",
    "such as",
    "example",
    "examples",
    "verification",
    "verify",
)

FOLLOWING_BOUNDING_MARKERS = (
    "verification",
    "verify",
    "reconciliation",
)


@dataclass(frozen=True)
class StoryFinding:
    code: str
    severity: str
    message: str
    phrase: str

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "phrase": self.phrase,
        }


def _ci_status_from_evidence(evidence: Mapping[str, Any] | None) -> str:
    if not evidence:
        return "unknown"
    status = evidence.get("ci_status")
    if status:
        return str(status)
    data = evidence.get("data")
    if isinstance(data, Mapping):
        pointer = data.get("latest_pointer")
        if isinstance(pointer, Mapping):
            return str(pointer.get("current_operation_remote_ci_status") or pointer.get("observed_ci_status") or "unknown")
    return str(evidence.get("status") or "unknown")


def _phrase_occurs_unbounded(lower_text: str, phrase: str) -> bool:
    start = 0
    needle = phrase.lower()
    while True:
        idx = lower_text.find(needle, start)
        if idx < 0:
            return False
        context = lower_text[max(0, idx - 160):idx]
        boundary = max(context.rfind(mark) for mark in ("\n", ".", ";", "!", "?"))
        if boundary >= 0:
            context = context[boundary + 1:]
        following = lower_text[idx + len(needle):idx + len(needle) + 48]
        if not any(marker in context for marker in NEGATION_MARKERS) and not any(
            marker in following for marker in FOLLOWING_BOUNDING_MARKERS
        ):
            return True
        start = idx + len(needle)


def audit_story_text(text: str, *, evidence: Mapping[str, Any] | None = None) -> dict[str, Any]:
    findings: list[StoryFinding] = []
    lower = text.lower()

    for phrase in REQUIRED_PUBLIC_PHRASES:
        if phrase not in text:
            findings.append(
                StoryFinding(
                    code="missing_public_core_phrase",
                    severity="warning",
                    message="Public story is missing a core EGRC phrase.",
                    phrase=phrase,
                )
            )

    for phrase in FORBIDDEN_UNBOUNDED_PHRASES:
        if _phrase_occurs_unbounded(lower, phrase):
            findings.append(
                StoryFinding(
                    code="forbidden_unbounded_phrase",
                    severity="error",
                    message="Public story contains an unbounded phrase that should be removed or evidence-gated.",
                    phrase=phrase,
                )
            )

    ci_status = _ci_status_from_evidence(evidence)
    if ci_status != "success":
        for phrase in CONDITIONAL_CI_GREEN_PHRASES:
            if _phrase_occurs_unbounded(lower, phrase):
                findings.append(
                    StoryFinding(
                        code="ci_or_closure_phrase_without_green_evidence",
                        severity="error",
                        message="Public story claims green, closure, or release while imported evidence is not success.",
                        phrase=phrase,
                    )
                )

    errors = [finding for finding in findings if finding.severity == "error"]
    warnings = [finding for finding in findings if finding.severity == "warning"]
    return {
        "schema": "EGRC-STORY-AUDIT-v0.1",
        "audited_at": now_utc(),
        "ok": len(errors) == 0,
        "ci_status": ci_status,
        "finding_count": len(findings),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "findings": [finding.to_dict() for finding in findings],
        "non_claim_lock": "Story audit checks public framing only. It does not prove truth, safety, correctness, green CI, wound closure, or release readiness.",
    }


def audit_story_file(path: str | Path, *, evidence: Mapping[str, Any] | None = None, out_path: str | Path | None = None) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    report = audit_story_text(text, evidence=evidence)
    if out_path:
        write_json(out_path, report)
    return report
