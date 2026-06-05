# Contributing

Thanks for your interest in improving Research Run Manager.

Good first contributions include:

- Improving documentation
- Adding examples for common research workflows
- Adding tests for edge cases
- Improving CSV or JSON summaries
- Suggesting small features through issues

Please keep the project lightweight and general-purpose. The core tool should avoid field-specific assumptions and avoid mandatory third-party dependencies unless there is a strong reason.

## Development Workflow

1. Create a virtual environment.
2. Install the project in editable mode.
3. Run the tests.

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

