# Examples

Examples are the fastest way to see the loop without Hermes.

Files:

- `ci-success.json`: CI evidence that allows a green claim.
- `ci-failure.json`: CI evidence that blocks a green claim.
- `false-green-claim.json`: A deliberately false green claim.
- `public-story-good.md`: Public story that passes the story audit.
- `public-story-bad.md`: Public story that should be blocked.

Run:

```bash
egrc check --claim examples/false-green-claim.json --root . --out .egrc/reports/example-report.json --wound-out .egrc/wounds/example-wound.json
```

Expected result: EGRC blocks the false green claim.
