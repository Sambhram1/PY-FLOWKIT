# PyFlowKit

[![PyPI version](https://badge.fury.io/py/pyflowkit.svg)](https://badge.fury.io/py/pyflowkit)
[![Tests](https://github.com/pyflowkit/pyflowkit/workflows/Tests/badge.svg)](https://github.com/pyflowkit/pyflowkit/actions?workflow=Tests)
[![Coverage](https://codecov.io/gh/pyflowkit/pyflowkit/branch/main/graph/badge.svg)](https://codecov.io/gh/pyflowkit/pyflowkit)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

A CLI-first data/AI workflow builder that lets you chain pipeline steps like "load → embed → store → serve" in a single TOML file and run with one command.

## 🎬 Demo

[![asciicast](https://asciinema.org/a/placeholder.svg)](https://asciinema.org/a/placeholder)

## ✨ Features

- **CLI-first**: Design and run pipelines from the command line
- **TOML Configuration**: Define workflows in simple, readable TOML files
- **DAG Engine**: Directed Acyclic Graph execution with dependency resolution
- **Pluggable Steps**: Extensible step system via entry points
- **Smart Caching**: DuckDB-powered caching with content-based invalidation
- **Rich UI**: Terminal-based DAG visualization with Textual
- **Type Safety**: Fully typed with mypy support
- **Built-in Steps**: CSV, API fetch, OpenAI prompts, Chroma vector store, Gradio serving

## 🚀 Quick Start

```bash
# Install PyFlowKit
pip install pyflowkit

# Create a new RAG pipeline project
pyflow new demo --template rag

# Navigate to project and run
cd demo
pyflow run

# View the DAG
pyflow viz
```

## 📦 Installation

### Basic Installation

```bash
pip install pyflowkit
```

### With Optional Dependencies

```bash
# For TUI visualization
pip install pyflowkit[viz]

# For Gradio serving
pip install pyflowkit[serve]

# Everything
pip install pyflowkit[all]
```

## 🛠 Usage

### Creating a New Project

```bash
pyflow new my-pipeline --template basic
```

Available templates:
- `basic`: Simple data processing pipeline
- `rag`: Retrieval-Augmented Generation workflow
- `ml`: Machine learning training pipeline

### Adding Steps

```bash
# Add steps interactively
pyflow add step --type csv
pyflow add step --type openai_prompt
pyflow add step --type chroma_upsert
```

### Running Pipelines

```bash
# Run once
pyflow run

# Run with file watching
pyflow run --watch
```

### Visualizing DAGs

```bash
# Open TUI DAG viewer
pyflow viz
```

## 📁 Project Structure

```
my-pipeline/
├── pipeline.toml          # Pipeline configuration
├── data/                  # Input/output data
├── cache/                 # DuckDB cache files
└── logs/                  # Execution logs
```

## 📋 Pipeline Configuration

Example `pipeline.toml`:

```toml
[pipeline]
name = "rag-demo"
description = "RAG pipeline with OpenAI and Chroma"

[[steps]]
id = "load_docs"
type = "csv"
config = { file = "data/documents.csv", columns = ["text"] }

[[steps]]
id = "embed_docs"
type = "openai_prompt"
depends_on = ["load_docs"]
config = { model = "text-embedding-ada-002", input_column = "text" }

[[steps]]
id = "store_vectors"
type = "chroma_upsert"
depends_on = ["embed_docs"]
config = { collection = "documents", persist_directory = "./chroma_db" }

[[steps]]
id = "serve_api"
type = "gradio_serve"
depends_on = ["store_vectors"]
config = { interface = "chat", port = 7860 }
```

## 🔌 Built-in Steps

| Step Type | Description | Config Options |
|-----------|-------------|----------------|
| `csv` | Load/save CSV files | `file`, `columns`, `output_file` |
| `api_fetch` | HTTP API requests | `url`, `method`, `headers`, `params` |
| `openai_prompt` | OpenAI API calls | `model`, `prompt`, `temperature` |
| `chroma_upsert` | Chroma vector store | `collection`, `persist_directory` |
| `gradio_serve` | Gradio web interface | `interface`, `port`, `share` |

## 🧩 Creating Custom Steps

```python
from pyflowkit.engine.step import Step, StepConfig
from pydantic import BaseModel

class MyStepConfig(StepConfig):
    param1: str
    param2: int = 42

class MyStep(Step[MyStepConfig]):
    """Custom step implementation."""
    
    def execute(self, inputs: dict) -> dict:
        # Your step logic here
        return {"output": "processed"}
```

Register via entry points in `pyproject.toml`:

```toml
[project.entry-points."pyflowkit.steps"]
my_step = "my_package.steps:MyStep"
```

## 🧪 Development

### Setup

```bash
git clone https://github.com/pyflowkit/pyflowkit.git
cd pyflowkit
pip install -e .[dev]
pre-commit install
```

### Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=pyflowkit --cov-report=html

# Type checking
mypy pyflowkit

# Linting
ruff check pyflowkit
```

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run pre-commit hooks
6. Submit a pull request

## 📞 Support

- 📖 [Documentation](https://pyflowkit.readthedocs.io)
- 🐛 [Issue Tracker](https://github.com/pyflowkit/pyflowkit/issues)
- 💬 [Discussions](https://github.com/pyflowkit/pyflowkit/discussions)

## 🙏 Acknowledgments

- [Typer](https://typer.tiangolo.com/) for the CLI framework
- [Textual](https://textual.textualize.io/) for the TUI
- [DuckDB](https://duckdb.org/) for caching
- [Rich](https://rich.readthedocs.io/) for beautiful terminal output
