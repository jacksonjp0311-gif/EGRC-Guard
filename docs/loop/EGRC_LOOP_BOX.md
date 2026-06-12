# EGRC Loop Box

The whole repo exists to run one loop.

```text
+------------------------------------------------------------------------------+
|                                EGRC GUARD LOOP                                |
+------------------------------------------------------------------------------+
| 0. INSTALL                                                                    |
|    pip install -e .                                                           |
|    Purpose: expose the `egrc` command and `python -m egrc_guard`.             |
|                                                                              |
| 1. INIT                                                                       |
|    egrc init --root .                                                         |
|    Purpose: create .egrc evidence/report/wound/seal folders.                  |
|                                                                              |
| 2. OBSERVE                                                                    |
|    egrc hermes-import --repo <path> --out-dir .egrc/hermes                    |
|    Purpose: translate external proof-state into EGRC evidence.                |
|                                                                              |
| 3. CLAIM                                                                      |
|    egrc claim --type ci_green --subject <id> --evidence <evidence.json>       |
|    Purpose: force the system to say exactly what it wants to assert.          |
|                                                                              |
| 4. CHECK                                                                      |
|    egrc check --claim <claim.json> --out <report.json> --wound-out <wound>    |
|    Purpose: allow or block the claim using evidence.                          |
|                                                                              |
| 5A. BLOCK -> WOUND                                                            |
|    output: .egrc/wounds/*.json                                                |
|    Purpose: turn failure into named structure and next legal moves.           |
|                                                                              |
| 5B. ALLOW -> SEAL                                                             |
|    egrc seal --report <report.json> --out <seal.json>                         |
|    Purpose: hash the report so the next run can rehydrate from proof-state.   |
|                                                                              |
| 6. STORY AUDIT                                                                |
|    egrc story-audit --text README.md --evidence <evidence.json>               |
|    Purpose: keep public language bounded by evidence and non-claim locks.     |
|                                                                              |
| 7. REHYDRATE                                                                  |
|    egrc rehydrate --seal <seal.json>                                          |
|    Purpose: begin the next run from sealed state instead of vague memory.     |
+------------------------------------------------------------------------------+
```

## Script Sequence

| Order | Script | Shell | Purpose |
| --- | --- | --- | --- |
| 1 | `scripts/egrc-demo.sh` | Bash | Install, run demo, block false green, seal, rehydrate |
| 1 | `scripts/egrc-demo.ps1` | PowerShell | Same as Bash demo |
| 2 | `scripts/story-audit.sh` | Bash | Show good story pass and bad story block |
| 2 | `scripts/story-audit.ps1` | PowerShell | Same as Bash story audit |
| 3 | `scripts/hermes-import.sh` | Bash | Import Hermes/RHP state, check generated claim, audit Hermes README |
| 3 | `scripts/hermes-import.ps1` | PowerShell | Same as Bash Hermes import |

## Command Exit Convention

- `0`: claim/story allowed
- `2`: claim/story blocked by EGRC policy
- other nonzero: tool/runtime error
