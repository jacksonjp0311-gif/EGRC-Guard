# egrc_guard Package

Runtime modules:

- `cli.py`: command-line interface.
- `core.py`: claim, evidence, check, wound, seal, and rehydrate logic.
- `hermes.py`: Hermes/RHP proof-state importer.
- `story.py`: public story and non-claim lock auditor.
- `__main__.py`: enables `python -m egrc_guard`.

The package should stay small. Complex integrations should enter through adapters that emit ordinary EGRC evidence records.
