# Contributing to PyFlowKit

Thank you for your interest in contributing to PyFlowKit! This document provides guidelines and information for contributors.

## Development Setup

1. **Fork and clone the repository**:
   ```bash
   git clone https://github.com/your-username/pyflowkit.git
   cd pyflowkit
   ```

2. **Set up development environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e .[dev]
   ```

3. **Install pre-commit hooks**:
   ```bash
   pre-commit install
   ```

## Development Workflow

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following the coding standards below

3. **Run tests**:
   ```bash
   pytest
   ```

4. **Run linting and formatting**:
   ```bash
   ruff check pyflowkit tests
   ruff format pyflowkit tests
   mypy pyflowkit
   ```

5. **Commit your changes**:
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

6. **Push and create a pull request**:
   ```bash
   git push origin feature/your-feature-name
   ```

## Coding Standards

### Code Style
- Follow PEP 8 style guidelines
- Use Ruff for linting and formatting
- Maximum line length: 88 characters
- Use type hints for all public APIs

### Commit Messages
Follow conventional commit format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `test:` for test additions/changes
- `refactor:` for code refactoring
- `chore:` for maintenance tasks

### Testing
- Write tests for all new functionality
- Maintain 100% test coverage for core engine
- Use pytest with fixtures and mocks
- Include integration tests where appropriate

### Documentation
- Add docstrings to all public functions and classes
- Update README.md if adding new features
- Include type annotations (PEP 561 compliance)
- Provide examples in docstrings

## Creating New Steps

To create a new step type:

1. **Create step implementation**:
   ```python
   # pyflowkit/steps/your_step.py
   from typing import Any, Dict
   from pydantic import Field
   from pyflowkit.engine.step import Step, StepConfig

   class YourStepConfig(StepConfig):
       param1: str = Field(..., description="Parameter description")
       param2: int = Field(42, description="Optional parameter")

   class YourStep(Step[YourStepConfig]):
       """Step for doing something useful."""
       
       def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
           # Your implementation here
           return {"output": "result"}
   ```

2. **Add to step registry**:
   ```python
   # pyflowkit/steps/__init__.py
   from .your_step import YourStep
   __all__.append("YourStep")
   ```

3. **Register entry point** in `pyproject.toml`:
   ```toml
   [project.entry-points."pyflowkit.steps"]
   your_step = "pyflowkit.steps.your_step:YourStep"
   ```

4. **Write tests**:
   ```python
   # tests/test_your_step.py
   def test_your_step():
       config = YourStepConfig(param1="value")
       step = YourStep("test", config)
       result = step.execute({})
       assert result["output"] == "result"
   ```

## Project Structure

```
pyflowkit/
├── __init__.py           # Package initialization
├── cli.py               # CLI interface (Typer)
├── engine/              # Core engine
│   ├── dag.py          # DAG implementation
│   ├── step.py         # Step base classes
│   ├── pipeline.py     # Pipeline configuration
│   ├── cache.py        # DuckDB caching
│   ├── runner.py       # Pipeline execution
│   └── step_registry.py # Step type management
├── steps/              # Built-in step implementations
├── ui/                 # User interface components
├── templates/          # Project templates
└── interactive.py      # Interactive CLI utilities
```

## Release Process

1. **Update version** in relevant files
2. **Update CHANGELOG.md** with new features/fixes
3. **Create a git tag**:
   ```bash
   git tag -a v1.0.0 -m "Release v1.0.0"
   git push origin v1.0.0
   ```
4. **GitHub Actions** will automatically build and publish to PyPI

## Getting Help

- **Issues**: Report bugs or request features via GitHub Issues
- **Discussions**: Use GitHub Discussions for questions and ideas
- **Discord**: Join our Discord server for real-time chat (link in README)

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). By participating, you are expected to uphold this code.

## License

By contributing to PyFlowKit, you agree that your contributions will be licensed under the MIT License.
