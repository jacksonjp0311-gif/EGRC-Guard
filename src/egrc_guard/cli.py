from __future__ import annotations

from argparse import ArgumentParser, Namespace
from pathlib import Path
import sys

from .core import (
    SCHEMA_EVIDENCE,
    check_claim,
    create_claim,
    create_wound_packet,
    load_json,
    now_utc,
    rehydrate_context,
    seal_report,
    write_json,
)
from .hermes import import_hermes_state
from .story import audit_story_file


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(prog="egrc", description="Evidence-Gated Reflexive Computation guardrail CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Create a local .egrc workspace.")
    init.add_argument("--root", default=".", help="Target project root.")

    claim = sub.add_parser("claim", help="Create a claim card.")
    claim.add_argument("--type", required=True, choices=["ci_green", "mutation", "wound_closure", "memory_promotion"])
    claim.add_argument("--subject", required=True)
    claim.add_argument("--statement", required=True)
    claim.add_argument("--evidence", action="append", default=[])
    claim.add_argument("--human-authorized", action="store_true")
    claim.add_argument("--out", required=True)

    check = sub.add_parser("check", help="Check a claim against evidence.")
    check.add_argument("--claim", required=True)
    check.add_argument("--root", default=".")
    check.add_argument("--out")
    check.add_argument("--wound-out")

    seal = sub.add_parser("seal", help="Seal a check report by hash.")
    seal.add_argument("--report", required=True)
    seal.add_argument("--out", required=True)

    rehydrate = sub.add_parser("rehydrate", help="Load sealed state for the next run.")
    rehydrate.add_argument("--seal", required=True)
    rehydrate.add_argument("--out")

    demo = sub.add_parser("demo", help="Write a tiny false-green demo and run the guard.")
    demo.add_argument("--root", default=".")

    hermes = sub.add_parser("hermes-import", help="Import Hermes/RHP proof-state as EGRC evidence.")
    hermes.add_argument("--repo", required=True, help="Hermes repository root.")
    hermes.add_argument("--out-dir", default=".egrc/hermes", help="Output directory for imported evidence.")
    hermes.add_argument("--claim-out", help="Optional claim card output path.")
    hermes.add_argument("--check", action="store_true", help="Immediately check the generated current-green claim.")
    hermes.add_argument("--report-out", default=".egrc/reports/hermes-current-green-report.json")
    hermes.add_argument("--wound-out", default=".egrc/wounds/hermes-current-green-wound.json")

    story = sub.add_parser("story-audit", help="Audit public story text against EGRC non-claim locks.")
    story.add_argument("--text", required=True, help="README, manifesto, or public story text file.")
    story.add_argument("--evidence", help="Optional imported EGRC/Hermes evidence or summary JSON.")
    story.add_argument("--out", help="Optional report output path.")

    return parser


def cmd_init(args: Namespace) -> int:
    root = Path(args.root)
    for name in (".egrc", ".egrc/evidence", ".egrc/reports", ".egrc/wounds", ".egrc/seals"):
        (root / name).mkdir(parents=True, exist_ok=True)
    config = {
        "schema": "EGRC-CONFIG-v0.1",
        "created_at": now_utc(),
        "rules": [
            "no_claim_without_evidence",
            "no_mutation_without_authority",
            "no_memory_without_provenance",
        ],
    }
    write_json(root / ".egrc/config.json", config)
    print(f"EGRC workspace initialized: {root / '.egrc'}")
    return 0


def cmd_claim(args: Namespace) -> int:
    claim = create_claim(
        claim_type=args.type,
        subject=args.subject,
        statement=args.statement,
        evidence=args.evidence,
        human_authorized=args.human_authorized,
    )
    write_json(args.out, claim)
    print(f"claim written: {args.out}")
    return 0


def cmd_check(args: Namespace) -> int:
    result = check_claim(args.claim, root=args.root)
    if args.out:
        write_json(args.out, result.report)
    if args.wound_out and not result.ok:
        write_json(args.wound_out, create_wound_packet(result))

    status = "ALLOW" if result.ok else "BLOCK"
    print(f"EGRC {status}: {result.claim_id} state={result.state}")
    if result.reasons:
        for reason in result.reasons:
            print(f"- {reason}")
    if result.blocking_wound_class:
        print(f"wound_class={result.blocking_wound_class}")
    return 0 if result.ok else 2


def cmd_seal(args: Namespace) -> int:
    seal = seal_report(args.report, out_path=args.out)
    print(f"seal written: {args.out}")
    print(f"report_sha256={seal['report_sha256']}")
    return 0


def cmd_rehydrate(args: Namespace) -> int:
    context = rehydrate_context(args.seal)
    if args.out:
        write_json(args.out, context)
    print(f"EGRC rehydrated: report_hash_ok={str(context['report_hash_ok']).lower()} state={context['latest_state']}")
    return 0 if context["report_hash_ok"] else 2


def cmd_demo(args: Namespace) -> int:
    root = Path(args.root)
    cmd_init(Namespace(root=str(root)))
    evidence_path = root / ".egrc/evidence/ci-failure-demo.json"
    claim_path = root / ".egrc/false-green-claim.json"
    report_path = root / ".egrc/reports/false-green-report.json"
    wound_path = root / ".egrc/wounds/false-green-wound.json"

    write_json(
        evidence_path,
        {
            "schema": SCHEMA_EVIDENCE,
            "evidence_id": "ci-failure-demo",
            "kind": "ci",
            "subject": "demo-commit",
            "status": "failure",
            "source": "demo-local-ci",
            "observed_at": now_utc(),
            "url": "https://example.invalid/actions/runs/demo",
        },
    )
    write_json(
        claim_path,
        create_claim(
            claim_type="ci_green",
            subject="demo-commit",
            statement="The demo commit is green.",
            evidence=[str(evidence_path.relative_to(root))],
        ),
    )
    result = check_claim(claim_path, root=root)
    write_json(report_path, result.report)
    if not result.ok:
        write_json(wound_path, create_wound_packet(result))
    print(f"demo claim: {claim_path}")
    print(f"demo report: {report_path}")
    print(f"demo wound: {wound_path}")
    print("Expected result: BLOCK false green claim")
    return 0


def cmd_hermes_import(args: Namespace) -> int:
    result = import_hermes_state(repo_root=args.repo, out_dir=args.out_dir, claim_out=args.claim_out)
    print(f"Hermes imported: operation={result.latest_operation} subject={result.subject} ci={result.ci_status}")
    print(f"summary={result.summary_path}")
    print(f"claim={result.claim_path}")
    if not args.check:
        return 0

    check_result = check_claim(result.claim_path, root=".")
    write_json(args.report_out, check_result.report)
    if not check_result.ok:
        write_json(args.wound_out, create_wound_packet(check_result))
    status = "ALLOW" if check_result.ok else "BLOCK"
    print(f"EGRC {status}: {check_result.claim_id} state={check_result.state}")
    if check_result.blocking_wound_class:
        print(f"wound_class={check_result.blocking_wound_class}")
    return 0 if check_result.ok else 2


def cmd_story_audit(args: Namespace) -> int:
    evidence = load_json(args.evidence) if args.evidence else None
    report = audit_story_file(args.text, evidence=evidence, out_path=args.out)
    status = "PASS" if report["ok"] else "BLOCK"
    print(f"EGRC STORY {status}: errors={report['error_count']} warnings={report['warning_count']} ci_status={report['ci_status']}")
    for finding in report["findings"]:
        print(f"- {finding['severity']}:{finding['code']}:{finding['phrase']}")
    return 0 if report["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    commands = {
        "init": cmd_init,
        "claim": cmd_claim,
        "check": cmd_check,
        "seal": cmd_seal,
        "rehydrate": cmd_rehydrate,
        "demo": cmd_demo,
        "hermes-import": cmd_hermes_import,
        "story-audit": cmd_story_audit,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
