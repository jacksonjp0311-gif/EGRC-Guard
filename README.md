# EGRC Guard

Evidence-Gated Reflexive Computation guardrail CLI.

## Human Entry Point

AI systems are being connected to real work faster than most teams can verify what those systems are actually claiming. The danger is not only that a model can hallucinate. The deeper danger is that a hallucinated claim can become operational state: a stale CI result, a false "green" status, an unauthorized mutation, a memory without provenance, or a public story that says more than the evidence supports.

EGRC Guard is a small tool for stopping that compounding step.

It asks every AI-assisted workflow to slow down at the exact point where damage usually begins:

```text
What are you claiming?
What evidence proves it?
Who authorized mutation?
Where will the next run recover truth from?
```

If the evidence is missing, stale, red, mismatched, or unauthorized, EGRC blocks the claim and emits a wound packet instead of letting the system pretend it is done.

This project grew out of the Hermes/RHP work: a year-long attempt to make AI-assisted software systems rehydrate from evidence instead of vague memory. The lesson was simple but hard-won:

> A model does not need new weights to behave better. It needs a better environment to re-enter.

That environment is made of explicit claims, machine-readable evidence, wound packets, sealed reports, story audits, and human authorization boundaries.

### What We Learned

- AI failure becomes safer when it is captured as evidence instead of hidden in chat history.
- A claim should be a structured object, not a sentence floating in a conversation.
- "Green" should come from an evidence record, not confidence.
- A blocked claim is not wasted work; it is a wound packet with next legal moves.
- Rehydration works best when future runs start from sealed proof-state.
- Public language needs guardrails too, because overclaiming the system is itself a failure mode.
- The human remains the authority boundary for durable mutation.

### Use It In 3 Minutes

PowerShell:

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\egrc-guard"
python -m pip install -e .
egrc demo --root .
```

Bash:

```bash
cd ~/OneDrive/Desktop/egrc-guard
python -m pip install -e .
egrc demo --root .
```

Expected result:

```text
EGRC BLOCK: false-green-demo state=claim_blocked
wound_class=ci_claim_without_green_evidence
```

That is the gift in miniature: a system tried to claim green, the evidence said failure, and EGRC refused to let the false claim compound.

## Core Law

```text
No claim without evidence.
No mutation without authority.
No memory without provenance.
```

EGRC Guard is a small, pip-installable reference implementation for stopping AI-assisted systems from compounding unverified operational state. It turns claims into cards, evidence into records, failed checks into wound packets, passed checks into sealed reports, and future runs into rehydrated proof-state.

## The One Loop

```text
+------------------------------------------------------------------------------+
|                                EGRC GUARD LOOP                                |
+------------------------------------------------------------------------------+
| install -> init -> observe -> claim -> check -> wound/seal -> story -> hydrate |
+------------------------------------------------------------------------------+
| install : pip install -e .                                                     |
| init    : egrc init --root .                                                   |
| observe : egrc hermes-import --repo <path> --out-dir .egrc/hermes              |
| claim   : egrc claim --type ci_green --subject <id> --evidence <file>          |
| check   : egrc check --claim <claim.json> --out <report> --wound-out <wound>   |
| wound   : blocked claims become .egrc/wounds/*.json                            |
| seal    : allowed reports become .egrc/seals/*.json                            |
| story   : egrc story-audit --text README.md --evidence <evidence-or-summary>   |
| hydrate : egrc rehydrate --seal <seal.json>                                    |
+------------------------------------------------------------------------------+
```

Full sequence: [docs/loop/EGRC_LOOP_BOX.md](docs/loop/EGRC_LOOP_BOX.md)

## CLI Entry Points

Console script:

```bash
egrc --help
```

Python module:

```bash
python -m egrc_guard --help
```

## Run The Scripts

Bash:

```bash
bash scripts/egrc-demo.sh
bash scripts/story-audit.sh
bash scripts/hermes-import.sh ~/OneDrive/Desktop/hermes-agent-evo
```

PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\egrc-demo.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\story-audit.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\hermes-import.ps1 -HermesRepo "$env:USERPROFILE\OneDrive\Desktop\hermes-agent-evo"
```

## RCC Nexus Map

This repo uses a small RCC Nexus layout so humans and AI sessions can orient quickly:

```text
README.md             human front door
docs/rcc-nexus/       repository map and navigation contract
docs/loop/            canonical EGRC loop box
docs/package/         pip/package usage
src/egrc_guard/       runtime package
examples/             tiny evidence and story fixtures
scripts/              Bash and PowerShell wrappers
tests/                validation surface
.egrc/                local evidence, reports, wounds, seals, imports
```

RCC Nexus details: [docs/rcc-nexus/README.md](docs/rcc-nexus/README.md)

## What It Catches

- A model says "CI is green" while evidence says `failure`, `pending`, or `unknown`.
- A tool wants durable mutation without human authorization.
- A system tries to close a wound without closure evidence.
- A memory promotion lacks provenance.
- A public README/post overclaims autonomy, safety, green CI, wound closure, or release.

## Basic Commands

Initialize an EGRC workspace:

```bash
egrc init --root .
```

Create a claim:

```bash
egrc claim \
  --type ci_green \
  --subject demo-commit \
  --statement "The demo commit is green." \
  --evidence examples/ci-failure.json \
  --out .egrc/current-claim.json
```

Check the claim:

```bash
egrc check \
  --claim .egrc/current-claim.json \
  --root . \
  --out .egrc/reports/current-report.json \
  --wound-out .egrc/wounds/current-wound.json
```

Seal and rehydrate:

```bash
egrc seal --report .egrc/reports/current-report.json --out .egrc/seals/latest-seal.json
egrc rehydrate --seal .egrc/seals/latest-seal.json
```

## Hermes/RHP Bridge

Import Hermes proof-state into EGRC evidence:

```bash
egrc hermes-import \
  --repo ~/OneDrive/Desktop/hermes-agent-evo \
  --out-dir .egrc/hermes \
  --check
```

This writes:

- `.egrc/hermes/hermes-rhp-state.json`
- `.egrc/hermes/hermes-current-operation-ci.json`
- `.egrc/hermes/hermes-authority-locks.json`
- `.egrc/hermes/hermes-lineage.json`
- `.egrc/hermes/hermes-current-green-claim.json`
- `.egrc/hermes/hermes-import-summary.json`

When Hermes says CI is `unknown`, `pending`, or `failure`, the generated green claim is blocked and a wound packet is emitted.

## Story Audit

Audit public language before publishing a README, post, manifesto, or project page:

```bash
egrc story-audit \
  --text README.md \
  --evidence .egrc/hermes/hermes-import-summary.json \
  --out .egrc/reports/story-audit.json
```

The auditor blocks unbounded phrases such as `fully autonomous`, `self-authorizing`, `cannot hallucinate`, and green/closure/release language when imported evidence is not green. It allows non-claim locks like "does not claim CI green."

## Claim Types

| Claim type | Required evidence |
| --- | --- |
| `ci_green` | All provided CI evidence for the subject must be `success` |
| `mutation` | Human authorization |
| `wound_closure` | Human authorization plus wound evidence with `status: closed` |
| `memory_promotion` | Human authorization plus provenance evidence with `status: verified` |

## Evidence Record

```json
{
  "schema": "EGRC-EVIDENCE-v0.1",
  "evidence_id": "ci-example",
  "kind": "ci",
  "subject": "commit-sha-or-operation-id",
  "status": "success",
  "source": "github-actions",
  "observed_at": "2026-06-12T00:00:00Z"
}
```

## Package Status

The project is pip-ready and local-installable now:

```bash
python -m pip install -e .
```

Build artifacts:

```bash
python -m pip install build
python -m build
```

Publish later after schema names and CLI contracts settle.

## Non-Claim Locks

This project does not claim AGI, consciousness, model-weight learning, truth, security, production readiness, or autonomous self-authorization. It is a guardrail pattern and reference implementation.
