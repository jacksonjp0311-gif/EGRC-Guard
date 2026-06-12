# RCC Nexus

RCC Nexus is the repository orientation layer. Its job is to make the repo readable by humans and navigable by AI sessions before they mutate anything.

EGRC Guard uses RCC Nexus as a small public structure:

```text
Human surface  -> README.md
Map surface    -> docs/rcc-nexus/README.md
Loop surface   -> docs/loop/EGRC_LOOP_BOX.md
Runtime surface-> src/egrc_guard/
Evidence surface -> .egrc/
Examples surface -> examples/
Validation surface -> tests/
Script surface -> scripts/
```

## Navigation Rule

If a person or AI lands anywhere in this repo, a local README should tell them:

1. What this folder is for.
2. Where it sits in the EGRC loop.
3. Which command or file matters next.

## Echo Location

The repo is centered on one operational law:

```text
No claim without evidence.
No mutation without authority.
No memory without provenance.
```

Every folder should either help observe evidence, make a claim, check a claim, emit a wound, seal a report, or rehydrate the next run.
