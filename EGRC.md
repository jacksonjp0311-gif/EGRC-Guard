# Evidence-Gated Reflexive Computation

Evidence-Gated Reflexive Computation, or EGRC, is a software pattern for making AI-assisted systems less likely to compound hallucinated operational state.

The model does not become safer because it magically changes its weights. It behaves better because the environment around it becomes structured:

1. Claims become explicit claim cards.
2. Evidence becomes machine-readable records.
3. Failed checks become wound packets.
4. Passed checks become sealed reports.
5. Future runs rehydrate from sealed reports.
6. Durable mutation remains behind human authorization.

The adaptation is environmental:

```text
Operational_Adaptation = delta(Validated_Environmental_Structure)
```

In plain language: the system improves when validated structure is added to the world the AI must operate inside.

## Core Law

```text
No claim without evidence.
No mutation without authority.
No memory without provenance.
```

## The Loop

```text
observe -> claim -> check -> block/allow -> wound/seal -> rehydrate
```

## Public Bridge

The first bridge is Hermes/RHP import:

```text
Hermes latest-rhp.json + final evidence
    -> EGRC evidence records
    -> EGRC current claim card
    -> EGRC check report
    -> wound packet or seal
```

This lets a complex proof-state machine export a small, public, inspectable guardrail surface.

The second bridge is story audit:

```text
public README/post/manifesto
    -> non-claim lock scan
    -> green/closure/release language check
    -> bounded story report
```

The gift is not only the runtime. It is also the discipline of explaining the runtime without overclaiming it.

## What EGRC Is Not

EGRC is not a claim of truth, AGI, consciousness, security, production readiness, or model-weight learning. It is a way to make operational claims inspectable before they are allowed to influence future action.
