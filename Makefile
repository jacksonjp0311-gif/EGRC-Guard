.PHONY: install test demo story-good story-bad hermes-import

install:
	python -m pip install -e .

test:
	python -m unittest discover -s tests -v

demo:
	egrc demo --root .

story-good:
	egrc story-audit --text examples/public-story-good.md --out .egrc/reports/public-story-good-audit.json

story-bad:
	egrc story-audit --text examples/public-story-bad.md --evidence examples/ci-failure.json --out .egrc/reports/public-story-bad-audit.json

hermes-import:
	egrc hermes-import --repo "$$HOME/OneDrive/Desktop/hermes-agent-evo" --out-dir .egrc/hermes --check
