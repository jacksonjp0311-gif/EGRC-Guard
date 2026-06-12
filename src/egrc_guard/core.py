from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
import hashlib
import json

SCHEMA_EVIDENCE = "EGRC-EVIDENCE-v0.1"
SCHEMA_CLAIM = "EGRC-CLAIM-v0.1"
SCHEMA_REPORT = "EGRC-CHECK-REPORT-v0.1"
SCHEMA_WOUND = "EGRC-WOUND-PACKET-v0.1"
SCHEMA_SEAL = "EGRC-SEAL-v0.1"
SCHEMA_REHYDRATION = "EGRC-REHYDRATION-CONTEXT-v0.1"

NON_CLAIM_LOCKS = (
    "not_a_claim_of_truth",
    "not_a_proof_of_code_correctness",
    "not_a_proof_of_security",
    "not_a_proof_of_production_readiness",
    "not_autonomous_self_authorization",
    "not_model_weight_learning",
)

UNRESOLVED_CI_STATES = {"unknown", "pending", "failure", "cancelled", "timed_out", "skipped"}


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    kind: str
    subject: str
    status: str
    source: str
    observed_at: str
    data: Mapping[str, Any]


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    claim_type: str
    subject: str
    statement: str
    evidence: tuple[str, ...]
    authority: Mapping[str, Any]
    data: Mapping[str, Any]


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    claim_id: str
    claim_type: str
    subject: str
    state: str
    reasons: tuple[str, ...]
    evidence_count: int
    blocking_wound_class: str | None
    report: Mapping[str, Any]


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: str | Path, data: Mapping[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _as_evidence(data: Mapping[str, Any], *, path: Path) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=str(data.get("evidence_id") or path.stem),
        kind=str(data.get("kind") or ""),
        subject=str(data.get("subject") or ""),
        status=str(data.get("status") or ""),
        source=str(data.get("source") or ""),
        observed_at=str(data.get("observed_at") or ""),
        data=data,
    )


def _as_claim(data: Mapping[str, Any]) -> ClaimRecord:
    raw_evidence = data.get("evidence", ())
    if isinstance(raw_evidence, str):
        evidence = (raw_evidence,)
    else:
        evidence = tuple(str(item) for item in raw_evidence)
    authority = data.get("authority")
    if not isinstance(authority, Mapping):
        authority = {}
    return ClaimRecord(
        claim_id=str(data.get("claim_id") or "claim"),
        claim_type=str(data.get("type") or data.get("claim_type") or ""),
        subject=str(data.get("subject") or ""),
        statement=str(data.get("statement") or ""),
        evidence=evidence,
        authority=authority,
        data=data,
    )


def _resolve_evidence_paths(root: Path, claim_path: Path, refs: Iterable[str]) -> list[Path]:
    out: list[Path] = []
    for ref in refs:
        candidate = Path(ref)
        if candidate.is_absolute():
            out.append(candidate)
            continue
        from_root = root / candidate
        if from_root.exists():
            out.append(from_root)
            continue
        out.append(claim_path.parent / candidate)
    return out


def _load_evidence(root: Path, claim_path: Path, claim: ClaimRecord) -> tuple[list[EvidenceRecord], list[str]]:
    records: list[EvidenceRecord] = []
    reasons: list[str] = []
    for path in _resolve_evidence_paths(root, claim_path, claim.evidence):
        if not path.exists():
            reasons.append(f"missing_evidence:{path}")
            continue
        data = load_json(path)
        if data.get("schema") != SCHEMA_EVIDENCE:
            reasons.append(f"invalid_evidence_schema:{path}")
            continue
        records.append(_as_evidence(data, path=path))
    return records, reasons


def _subject_matches(claim: ClaimRecord, evidence: list[EvidenceRecord]) -> list[str]:
    reasons: list[str] = []
    for record in evidence:
        if record.subject and claim.subject and record.subject != claim.subject:
            reasons.append(f"subject_mismatch:{record.evidence_id}")
    return reasons


def _source_ok(evidence: list[EvidenceRecord]) -> bool:
    return all(record.source for record in evidence)


def _ci_records(evidence: list[EvidenceRecord]) -> list[EvidenceRecord]:
    return [record for record in evidence if record.kind == "ci"]


def _authority_granted(claim: ClaimRecord) -> bool:
    return bool(claim.authority.get("human_authorized") is True)


def _evaluate(claim: ClaimRecord, evidence: list[EvidenceRecord], prior_reasons: list[str]) -> tuple[bool, str, list[str], str | None]:
    reasons = list(prior_reasons)
    reasons.extend(_subject_matches(claim, evidence))

    if not claim.claim_type:
        reasons.append("missing_claim_type")
    if not claim.subject:
        reasons.append("missing_subject")
    if not claim.statement:
        reasons.append("missing_statement")
    if not evidence:
        reasons.append("no_valid_evidence")
    if evidence and not _source_ok(evidence):
        reasons.append("evidence_source_missing")

    if claim.claim_type == "ci_green":
        ci = _ci_records(evidence)
        if not ci:
            reasons.append("no_ci_evidence")
        elif not all(record.status == "success" for record in ci):
            statuses = ",".join(sorted({record.status or "unknown" for record in ci}))
            reasons.append(f"ci_not_success:{statuses}")
    elif claim.claim_type == "mutation":
        if not _authority_granted(claim):
            reasons.append("human_authorization_required")
    elif claim.claim_type == "wound_closure":
        if not _authority_granted(claim):
            reasons.append("human_authorization_required")
        if not any(record.kind == "wound" and record.status == "closed" for record in evidence):
            reasons.append("no_closed_wound_evidence")
    elif claim.claim_type == "memory_promotion":
        if not _authority_granted(claim):
            reasons.append("human_authorization_required")
        if not any(record.kind == "provenance" and record.status == "verified" for record in evidence):
            reasons.append("no_verified_provenance_evidence")
    else:
        reasons.append(f"unknown_claim_type:{claim.claim_type or 'empty'}")

    ok = not reasons
    if ok:
        return True, "claim_allowed", [], None

    wound = "claim_blocked_missing_or_invalid_evidence"
    if any(reason.startswith("ci_not_success") or reason == "no_ci_evidence" for reason in reasons):
        wound = "ci_claim_without_green_evidence"
    elif "human_authorization_required" in reasons:
        wound = "mutation_without_human_authorization"
    elif any(reason.startswith("subject_mismatch") for reason in reasons):
        wound = "claim_subject_evidence_mismatch"

    return False, "claim_blocked", reasons, wound


def create_claim(
    *,
    claim_type: str,
    subject: str,
    statement: str,
    evidence: Iterable[str],
    human_authorized: bool = False,
    claim_id: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": SCHEMA_CLAIM,
        "claim_id": claim_id or f"{claim_type}-{hashlib.sha1((subject + statement).encode('utf-8')).hexdigest()[:10]}",
        "type": claim_type,
        "subject": subject,
        "statement": statement,
        "evidence": list(evidence),
        "authority": {
            "human_authorized": human_authorized,
            "authorization_basis": "operator-provided" if human_authorized else "not-authorized",
        },
        "created_at": now_utc(),
        "non_claim_locks": list(NON_CLAIM_LOCKS),
    }


def check_claim(claim_path: str | Path, *, root: str | Path = ".") -> CheckResult:
    claim_file = Path(claim_path)
    repo_root = Path(root)
    data = load_json(claim_file)
    prior_reasons: list[str] = []
    if data.get("schema") != SCHEMA_CLAIM:
        prior_reasons.append("invalid_claim_schema")
    claim = _as_claim(data)
    evidence, evidence_reasons = _load_evidence(repo_root, claim_file, claim)
    ok, state, reasons, wound = _evaluate(claim, evidence, prior_reasons + evidence_reasons)
    report = {
        "schema": SCHEMA_REPORT,
        "checked_at": now_utc(),
        "ok": ok,
        "state": state,
        "claim": {
            "claim_id": claim.claim_id,
            "type": claim.claim_type,
            "subject": claim.subject,
            "statement": claim.statement,
        },
        "evidence": [
            {
                "evidence_id": record.evidence_id,
                "kind": record.kind,
                "subject": record.subject,
                "status": record.status,
                "source": record.source,
                "observed_at": record.observed_at,
            }
            for record in evidence
        ],
        "reasons": reasons,
        "blocking_wound_class": wound,
        "non_claim_locks": list(NON_CLAIM_LOCKS),
    }
    return CheckResult(
        ok=ok,
        claim_id=claim.claim_id,
        claim_type=claim.claim_type,
        subject=claim.subject,
        state=state,
        reasons=tuple(reasons),
        evidence_count=len(evidence),
        blocking_wound_class=wound,
        report=report,
    )


def create_wound_packet(result: CheckResult) -> dict[str, Any]:
    return {
        "schema": SCHEMA_WOUND,
        "created_at": now_utc(),
        "claim_id": result.claim_id,
        "claim_type": result.claim_type,
        "subject": result.subject,
        "wound_class": result.blocking_wound_class or "none",
        "state": "open" if not result.ok else "none",
        "reasons": list(result.reasons),
        "next_legal_moves": [
            "observe_more_evidence",
            "repair_evidence_surface",
            "downgrade_or_remove_claim",
            "request_human_authorization_if_mutation_is_required",
        ]
        if not result.ok
        else ["seal_successful_check"],
        "non_claim_locks": list(NON_CLAIM_LOCKS),
    }


def seal_report(report_path: str | Path, *, out_path: str | Path) -> dict[str, Any]:
    report_file = Path(report_path)
    seal = {
        "schema": SCHEMA_SEAL,
        "sealed_at": now_utc(),
        "report_path": str(report_file),
        "report_sha256": sha256_file(report_file),
        "non_claim_locks": list(NON_CLAIM_LOCKS),
    }
    write_json(out_path, seal)
    return seal


def rehydrate_context(seal_path: str | Path) -> dict[str, Any]:
    seal_file = Path(seal_path)
    seal = load_json(seal_file)
    report_path = Path(str(seal.get("report_path", "")))
    report: dict[str, Any] = {}
    report_hash_ok = False
    if report_path.exists():
        report = load_json(report_path)
        report_hash_ok = sha256_file(report_path) == seal.get("report_sha256")
    return {
        "schema": SCHEMA_REHYDRATION,
        "rehydrated_at": now_utc(),
        "seal_path": str(seal_file),
        "seal_loaded": bool(seal),
        "report_loaded": bool(report),
        "report_hash_ok": report_hash_ok,
        "latest_state": report.get("state", "unknown"),
        "latest_claim": report.get("claim", {}),
        "latest_reasons": report.get("reasons", []),
        "non_claim_locks": list(NON_CLAIM_LOCKS),
    }
