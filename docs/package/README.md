# Package

EGRC Guard is pip-ready.

Local editable install:

```bash
python -m pip install -e .
```

Run as a console script:

```bash
egrc --help
```

Run as a Python module:

```bash
python -m egrc_guard --help
```

Build a distribution:

```bash
python -m pip install build
python -m build
```

Publish later, after the public API settles:

```bash
python -m twine upload dist/*
```

Publishing should wait until schemas are stable enough that users can depend on them.
