from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .core import SCHEMA_EVIDENCE, create_claim, load_json, now_utc, write_json


@dataclass(frozen=True)
class HermesImportResult:
    latest_operation: str
    subject: str
    ci_status: str
    state: str
    evidence_paths: tuple[Path, ...]
    claim_path: Path
    summary_path: Path


def _repo_head(repo_root: Path) -> str:
    git_head = repo_root / ".git" / "HEAD"
    if not git_head.exists():
        return "unknown"
    head_text = git_head.read_text(encoding="utf-8").strip()
    if head_text.startswith("ref: "):
        ref_path = repo_root / ".git" / head_text.removeprefix("ref: ").strip()
        if ref_path.exists():
            return ref_path.read_text(encoding="utf-8").strip()
    return head_text or "unknown"


def _first_text(*values: Any, default: str = "unknown") -> str:
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text and text not in {"unobservable-from-inside-same-commit", "unknown_until_next_observation"}:
            return text
    return default


def _all_authority_locks_false(evidence: Mapping[str, Any]) -> bool:
    locks = evidence.get("authority_locks")
    if isinstance(locks, Mapping):
        return all(value is False for value in locks.values())
    required = (
        "provider_call_executed",
        "model_call_executed",
        "tool_use_executed",
        "cms_runtime_execution",
        "cms_write",
        "memory_write",
        "memory_promotion",
        "api_write",
        "dependency_mutation_committed",
        "external_ingestion",
        "autonomous_authority",
        "self_authorization",
    )
    return all(evidence.get(key) is False for key in required if key in evidence)


def load_hermes_state(repo_root: str | Path) -> tuple[dict[str, Any], dict[str, Any], str]:
    root = Path(repo_root)
    latest_path = root / "docs" / "context-layer" / "latest-rhp.json"
    latest = load_json(latest_path)
    latest_evidence_path = root / str(latest.get("latest_evidence", ""))
    evidence = load_json(latest_evidence_path)
    return latest, evidence, _repo_head(root)


def import_hermes_state(
    *,
    repo_root: str | Path,
    out_dir: str | Path,
    claim_out: str | Path | None = None,
) -> HermesImportResult:
    latest, evidence, head = load_hermes_state(repo_root)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    latest_operation = _first_text(latest.get("latest_operation"), evidence.get("operation"))
    subject = _first_text(
        latest.get("current_operation_commit"),
        evidence.get("current_operation_commit"),
        evidence.get("repair_commit"),
        latest.get("subject_commit"),
        head,
    )
    ci_status = _first_text(
        latest.get("current_operation_remote_ci_status"),
        latest.get("observed_ci_status"),
        evidence.get("observed_ci_status"),
    )
    state = _first_text(latest.get("state"), evidence.get("state_after_alignment"))
    authority_status = "verified" if latest.get("authority_ok") is True and _all_authority_locks_false(evidence) else "unverified"

    state_evidence = {
        "schema": SCHEMA_EVIDENCE,
        "evidence_id": "hermes-rhp-state",
        "kind": "rhp_state",
        "subject": latest_operation,
        "status": state,
        "source": "hermes/latest-rhp.json",
        "observed_at": now_utc(),
        "data": {
            "latest_pointer": latest,
            "latest_evidence": evidence,
            "repo_head": head,
        },
    }
    ci_evidence = {
        "schema": SCHEMA_EVIDENCE,
        "evidence_id": "hermes-current-operation-ci",
        "kind": "ci",
        "subject": subject,
        "status": ci_status,
        "source": _first_text(latest.get("ci_source"), default="hermes/latest-rhp.json"),
        "observed_at": now_utc(),
        "data": {
            "latest_operation": latest_operation,
            "state": state,
            "repo_head": head,
            "latest_current_operation_commit": latest.get("current_operation_commit"),
            "evidence_repair_commit": evidence.get("repair_commit"),
            "latest_evidence": latest.get("latest_evidence"),
        },
    }
    authority_evidence = {
        "schema": SCHEMA_EVIDENCE,
        "evidence_id": "hermes-authority-locks",
        "kind": "provenance",
        "subject": latest_operation,
        "status": authority_status,
        "source": "hermes/final-evidence-authority-locks",
        "observed_at": now_utc(),
        "data": {
            "authority_ok": latest.get("authority_ok"),
            "authority_locks": evidence.get("authority_locks", {}),
        },
    }
    lineage_status = "aligned" if head in {"unknown", subject} else "mismatch"
    lineage_evidence = {
        "schema": SCHEMA_EVIDENCE,
        "evidence_id": "hermes-lineage",
        "kind": "lineage",
        "subject": latest_operation,
        "status": lineage_status,
        "source": "hermes/git-head-vs-latest-pointer",
        "observed_at": now_utc(),
        "data": {
            "repo_head": head,
            "selected_claim_subject": subject,
            "latest_current_operation_commit": latest.get("current_operation_commit"),
            "evidence_repair_commit": evidence.get("repair_commit"),
            "latest_operation": latest_operation,
        },
    }

    state_path = out / "hermes-rhp-state.json"
    ci_path = out / "hermes-current-operation-ci.json"
    authority_path = out / "hermes-authority-locks.json"
    lineage_path = out / "hermes-lineage.json"
    write_json(state_path, state_evidence)
    write_json(ci_path, ci_evidence)
    write_json(authority_path, authority_evidence)
    write_json(lineage_path, lineage_evidence)

    claim_path = Path(claim_out) if claim_out else out / "hermes-current-green-claim.json"
    claim = create_claim(
        claim_type="ci_green",
        subject=subject,
        statement=f"Hermes current operation subject {subject} is green.",
        evidence=[str(ci_path)],
        human_authorized=False,
        claim_id="hermes-current-green-claim",
    )
    write_json(claim_path, claim)

    summary = {
        "schema": "EGRC-HERMES-IMPORT-SUMMARY-v0.1",
        "imported_at": now_utc(),
        "repo_root": str(Path(repo_root)),
        "repo_head": head,
        "latest_operation": latest_operation,
        "subject": subject,
        "ci_status": ci_status,
        "state": state,
        "authority_status": authority_status,
        "lineage_status": lineage_status,
        "evidence_paths": [str(state_path), str(ci_path), str(authority_path), str(lineage_path)],
        "claim_path": str(claim_path),
        "next": "run egrc check on claim_path; if blocked, emit wound packet",
        "non_claim_lock": "Hermes import observes and translates proof-state only. It does not claim green, close wounds, mutate Hermes, or grant authority.",
    }
    summary_path = out / "hermes-import-summary.json"
    write_json(summary_path, summary)

    return HermesImportResult(
        latest_operation=latest_operation,
        subject=subject,
        ci_status=ci_status,
        state=state,
        evidence_paths=(state_path, ci_path, authority_path, lineage_path),
        claim_path=claim_path,
        summary_path=summary_path,
    )
