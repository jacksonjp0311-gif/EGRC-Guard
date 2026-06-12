# Tests

Tests use Python `unittest` only, so the repo can validate without installing pytest.

Run:

```bash
python -m unittest discover -s tests -v
```

Coverage focus:

- false green claims block
- true green claims pass
- mixed CI evidence blocks
- mutation requires authorization
- seal and rehydrate work
- UTF-8 BOM JSON loads
- Hermes import creates an EGRC-blocked green claim when CI is not success
- story audit blocks unbounded language while allowing non-claim locks
