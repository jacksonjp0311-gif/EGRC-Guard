from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from egrc_guard.core import (  # noqa: E402
    SCHEMA_EVIDENCE,
    check_claim,
    create_claim,
    create_wound_packet,
    now_utc,
    rehydrate_context,
    seal_report,
    load_json,
    write_json,
)
from egrc_guard.hermes import import_hermes_state  # noqa: E402
from egrc_guard.story import audit_story_text  # noqa: E402


class EgrcGuardTests(unittest.TestCase):
    def test_false_green_claim_is_blocked(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            evidence_path = root / "ci.json"
            claim_path = root / "claim.json"
            write_json(
                evidence_path,
                {
                    "schema": SCHEMA_EVIDENCE,
                    "evidence_id": "ci-red",
                    "kind": "ci",
                    "subject": "abc123",
                    "status": "failure",
                    "source": "unit-test",
                    "observed_at": now_utc(),
                },
            )
            write_json(
                claim_path,
                create_claim(
                    claim_type="ci_green",
                    subject="abc123",
                    statement="Commit abc123 is green.",
                    evidence=[str(evidence_path)],
                ),
            )

            result = check_claim(claim_path, root=root)

            self.assertFalse(result.ok)
            self.assertEqual(result.blocking_wound_class, "ci_claim_without_green_evidence")
            self.assertIn("ci_not_success:failure", result.reasons)

    def test_green_claim_is_allowed_with_success_ci(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            evidence_path = root / "ci.json"
            claim_path = root / "claim.json"
            write_json(
                evidence_path,
                {
                    "schema": SCHEMA_EVIDENCE,
                    "evidence_id": "ci-green",
                    "kind": "ci",
                    "subject": "abc123",
                    "status": "success",
                    "source": "unit-test",
                    "observed_at": now_utc(),
                },
            )
            write_json(
                claim_path,
                create_claim(
                    claim_type="ci_green",
                    subject="abc123",
                    statement="Commit abc123 is green.",
                    evidence=[str(evidence_path)],
                ),
            )

            result = check_claim(claim_path, root=root)

            self.assertTrue(result.ok)
            self.assertEqual(result.reasons, ())

    def test_green_claim_blocks_mixed_ci_evidence(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            success_path = root / "ci-success.json"
            failure_path = root / "ci-failure.json"
            claim_path = root / "claim.json"
            base = {
                "schema": SCHEMA_EVIDENCE,
                "kind": "ci",
                "subject": "abc123",
                "source": "unit-test",
                "observed_at": now_utc(),
            }
            write_json(success_path, {**base, "evidence_id": "ci-green", "status": "success"})
            write_json(failure_path, {**base, "evidence_id": "ci-red", "status": "failure"})
            write_json(
                claim_path,
                create_claim(
                    claim_type="ci_green",
                    subject="abc123",
                    statement="Commit abc123 is green.",
                    evidence=[str(success_path), str(failure_path)],
                ),
            )

            result = check_claim(claim_path, root=root)

            self.assertFalse(result.ok)
            self.assertEqual(result.blocking_wound_class, "ci_claim_without_green_evidence")
            self.assertIn("ci_not_success:failure,success", result.reasons)

    def test_mutation_requires_human_authorization(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            evidence_path = root / "note.json"
            claim_path = root / "claim.json"
            write_json(
                evidence_path,
                {
                    "schema": SCHEMA_EVIDENCE,
                    "evidence_id": "mutation-context",
                    "kind": "proposal",
                    "subject": "abc123",
                    "status": "ready",
                    "source": "unit-test",
                    "observed_at": now_utc(),
                },
            )
            write_json(
                claim_path,
                create_claim(
                    claim_type="mutation",
                    subject="abc123",
                    statement="Apply a durable mutation.",
                    evidence=[str(evidence_path)],
                    human_authorized=False,
                ),
            )

            result = check_claim(claim_path, root=root)
            wound = create_wound_packet(result)

            self.assertFalse(result.ok)
            self.assertEqual(result.blocking_wound_class, "mutation_without_human_authorization")
            self.assertEqual(wound["state"], "open")

    def test_seal_and_rehydrate_context(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            report_path = root / "report.json"
            seal_path = root / "seal.json"
            write_json(report_path, {"schema": "EGRC-CHECK-REPORT-v0.1", "state": "claim_allowed", "reasons": []})

            seal_report(report_path, out_path=seal_path)
            context = rehydrate_context(seal_path)

            self.assertTrue(context["report_loaded"])
            self.assertTrue(context["report_hash_ok"])
            self.assertEqual(context["latest_state"], "claim_allowed")

    def test_load_json_accepts_utf8_bom(self) -> None:
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bom.json"
            path.write_text("\ufeff{\"ok\": true}\n", encoding="utf-8")

            data = load_json(path)

            self.assertTrue(data["ok"])

    def test_hermes_import_creates_blocking_current_green_claim(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            hermes = root / "hermes"
            out = root / "out"
            (hermes / ".git").mkdir(parents=True)
            (hermes / ".git" / "HEAD").write_text("abc123\n", encoding="utf-8")
            evidence_rel = "docs/context-layer/ops/RHP-X-final-evidence.json"
            write_json(
                hermes / "docs/context-layer/latest-rhp.json",
                {
                    "schema": "RHP-LATEST-POINTER-v2.1",
                    "latest_operation": "RHP-X",
                    "latest_evidence": evidence_rel,
                    "current_operation_commit": "abc123",
                    "current_operation_remote_ci_status": "unknown",
                    "state": "CI_STILL_UNKNOWN",
                    "ci_source": "unit-test",
                    "authority_ok": True,
                },
            )
            write_json(
                hermes / evidence_rel,
                {
                    "schema": "RHP-X-final-evidence",
                    "operation": "RHP-X",
                    "observed_ci_status": "unknown",
                    "autonomous_authority": False,
                    "self_authorization": False,
                    "authority_locks": {
                        "provider_call_executed": False,
                        "model_call_executed": False,
                        "tool_use_executed": False,
                        "cms_runtime_execution": False,
                        "cms_write": False,
                        "memory_write": False,
                        "memory_promotion": False,
                        "api_write": False,
                        "dependency_mutation_committed": False,
                        "external_ingestion": False,
                        "autonomous_authority": False,
                        "self_authorization": False,
                    },
                },
            )

            imported = import_hermes_state(repo_root=hermes, out_dir=out)
            result = check_claim(imported.claim_path, root=root)

            self.assertEqual(imported.ci_status, "unknown")
            self.assertFalse(result.ok)
            self.assertEqual(result.blocking_wound_class, "ci_claim_without_green_evidence")

    def test_story_audit_blocks_unbounded_public_claims(self) -> None:
        report = audit_story_text(
            "No claim without evidence.\nNo mutation without authority.\nNo memory without provenance.\n"
            "This is fully autonomous and all checks are green.",
            evidence={"ci_status": "failure"},
        )

        self.assertFalse(report["ok"])
        codes = {finding["code"] for finding in report["findings"]}
        self.assertIn("forbidden_unbounded_phrase", codes)
        self.assertIn("ci_or_closure_phrase_without_green_evidence", codes)

    def test_story_audit_passes_bounded_public_story(self) -> None:
        report = audit_story_text(
            "No claim without evidence.\nNo mutation without authority.\nNo memory without provenance.\n"
            "EGRC blocks unverified operational claims and emits wound packets.",
            evidence={"ci_status": "unknown"},
        )

        self.assertTrue(report["ok"])
        self.assertEqual(report["error_count"], 0)

    def test_story_audit_allows_non_claim_lock_language(self) -> None:
        report = audit_story_text(
            "No claim without evidence.\nNo mutation without authority.\nNo memory without provenance.\n"
            "This does not claim CI green, is not self-authorizing, and does not claim wound closed.",
            evidence={"ci_status": "failure"},
        )

        self.assertTrue(report["ok"])
        self.assertEqual(report["error_count"], 0)

    def test_story_audit_allows_forbidden_and_verification_contexts(self) -> None:
        report = audit_story_text(
            "No claim without evidence.\nNo mutation without authority.\nNo memory without provenance.\n"
            "Forbidden: claim remote CI green.\nNext: CI green verification.\nRHP CI Green Reconciliation.",
            evidence={"ci_status": "failure"},
        )

        self.assertTrue(report["ok"])
        self.assertEqual(report["error_count"], 0)

    def test_story_audit_allows_explanatory_forbidden_examples(self) -> None:
        report = audit_story_text(
            "No claim without evidence.\nNo mutation without authority.\nNo memory without provenance.\n"
            "The auditor blocks unbounded phrases such as fully autonomous and cannot hallucinate.",
            evidence={"ci_status": "failure"},
        )

        self.assertTrue(report["ok"])
        self.assertEqual(report["error_count"], 0)


if __name__ == "__main__":
    unittest.main()
