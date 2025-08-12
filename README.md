# 🚀 PyFlowKit

**Build AI workflows in 3 commands**: Create → Configure → Run. Chain data processing, LLM calls, and vector databases using simple TOML files.

```bash
pip install pyflowkit                    # Install
pyflow new my-rag --template rag        # Create RAG pipeline  
pyflow run                               # Execute workflow
```

[![PyPI version](https://badge.fury.io/py/pyflowkit.svg)](https://badge.fury.io/py/pyflowkit)
[![Tests](https://github.com/pyflowkit/pyflowkit/workflows/Tests/badge.svg)](https://github.com/pyflowkit/pyflowkit/actions?workflow=Tests)

![PyFlowKit Demo](https://via.placeholder.com/800x400/2563eb/ffffff?text=PyFlowKit+Demo+%E2%80%A2+Creating+RAG+Pipeline+in+30s)

## ✨ What PyFlowKit Does

🔗 **Chain AI workflows** - Connect data loading → embeddings → vector DB → chat UI in minutes  
⚡ **Smart execution** - Automatic dependency resolution, parallel processing, and intelligent caching  
🎯 **Zero boilerplate** - Pre-built templates for RAG, ML pipelines, and data processing

## 🎬 See It In Action

Create a complete RAG (Retrieval-Augmented Generation) system:

```bash
# Create RAG project with documents → embeddings → chat interface  
pyflow new my-assistant --template rag
cd my-assistant

# Run the entire pipeline: CSV → OpenAI → Chroma → Gradio
pyflow run

# 🎉 Chat interface available at http://localhost:7860
```

View your workflow as a beautiful DAG:

```bash
pyflow viz
```

```
🌳 DAG Structure:
├─ load_documents (csv)
  ├─ generate_embeddings (openai) ← depends on: load_documents  
  ├─ store_vectors (chroma) ← depends on: generate_embeddings
  ├─ serve_chat (gradio) ← depends on: store_vectors
```

## 🚀 Quick Start

### 1. Install

```bash
pip install pyflowkit
```

### 2. Create Your First Pipeline

```bash
# Choose from ready-made templates
pyflow new demo --template rag      # RAG system
pyflow new demo --template ml       # ML training  
pyflow new demo --template basic    # Data processing
```

### 3. Run & Monitor

```bash
cd demo
pyflow run          # Execute pipeline
pyflow status       # Check progress  
pyflow viz          # Visualize DAG
pyflow clean --cache # Clear cache
```

## � Templates & Examples

### RAG Pipeline (`--template rag`)
Creates a complete retrieval-augmented generation system:
- 📄 Load documents from CSV
- 🧠 Generate embeddings with OpenAI  
- 🗄️ Store in Chroma vector database
- 💬 Serve chat interface with Gradio

### ML Pipeline (`--template ml`)  
Machine learning training workflow:
- 📊 Load training data
- 🔧 Preprocess features
- 🤖 Train model via API
- � Evaluate & save results

### Basic Pipeline (`--template basic`)
Simple data processing:
- 📥 Load CSV data
- 🌐 Process via API calls
- 💾 Save results

## � Configuration

Define workflows in simple TOML files:

```toml
[pipeline]
name = "my-rag-system"
description = "RAG with OpenAI and Chroma"

[[steps]]
id = "load_docs" 
type = "csv"
config = { file = "data/docs.csv", columns = ["title", "content"] }

[[steps]]
id = "embed_docs"
type = "openai_prompt" 
depends_on = ["load_docs"]
config = { model = "text-embedding-ada-002", input_column = "content" }

[[steps]]
id = "store_vectors"
type = "chroma_upsert"
depends_on = ["embed_docs"] 
config = { collection = "docs", persist_directory = "./chroma_db" }

[[steps]]  
id = "serve_chat"
type = "gradio_serve"
depends_on = ["store_vectors"]
config = { interface = "chat", port = 7860 }
```

## 🧩 Built-in Steps

| Step | Description | Use Case |
|------|-------------|----------|
| `csv` | Load/save CSV files | Data ingestion & export |
| `api_fetch` | HTTP requests | External API integration |
| `openai_prompt` | OpenAI API calls | LLM processing & embeddings |
| `chroma_upsert` | Vector database ops | Similarity search & RAG |
| `gradio_serve` | Web interfaces | Interactive demos & UIs |

## 🎯 Features

- **🖥️ CLI-First**: Design and run pipelines from terminal
- **📊 DAG Engine**: Automatic dependency resolution & parallel execution
- **⚡ Smart Caching**: DuckDB-powered caching avoids expensive re-runs
- **🔌 Extensible**: Plugin system for custom steps
- **📱 Rich TUI**: Beautiful terminal visualization
- **🛡️ Type Safe**: Full mypy support with Pydantic validation
- **📋 Templates**: Production-ready workflow templates

## 📚 Advanced Usage

### Watch Mode
```bash
pyflow run --watch  # Re-run on file changes
```

### Custom Steps
```bash
pyflow add --type custom_step  # Add your own step types
```

### Cache Management  
```bash
pyflow clean --cache    # Clear step cache
pyflow clean --logs     # Clear execution logs
pyflow clean --all      # Reset everything
```

### Pipeline Validation
```bash
pyflow validate         # Check configuration
```

## 📦 Installation Options

```bash
# Basic installation
pip install pyflowkit

# With visualization support
pip install pyflowkit[viz]

# With web serving support  
pip install pyflowkit[serve]

# Everything included
pip install pyflowkit[all]
```

## 🚀 Publishing & Deployment

Ready to share your workflow? PyFlowKit projects are self-contained:

```bash
# Share project folder - everything is included
tar -czf my-pipeline.tar.gz my-pipeline/

# Or version control
git init
git add .
git commit -m "My awesome pipeline"
```

## �️ Development

### Setup Development Environment

```bash
git clone https://github.com/yourusername/pyflowkit.git
cd pyflowkit
pip install -e .[dev]
pre-commit install
```

### Run Tests

```bash
pytest                          # Run tests
pytest --cov=pyflowkit         # With coverage
mypy pyflowkit                 # Type checking
ruff check pyflowkit          # Linting
```

## 🤝 Contributing

1. Fork & clone the repository
2. Create feature branch: `git checkout -b feature-name`
3. Make changes & add tests
4. Run: `pre-commit run --all-files`
5. Submit pull request

## � License

MIT License - see [LICENSE](LICENSE) for details.

---

**Ready to build AI workflows?** `pip install pyflowkit` and start chaining your pipeline steps! 🚀
