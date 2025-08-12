"""Project templates for PyFlowKit."""

import shutil
import toml
from pathlib import Path
from typing import Dict, Any

__all__ = ["create_project", "get_available_templates"]


def get_available_templates() -> Dict[str, str]:
    """Get available project templates.
    
    Returns:
        Dictionary mapping template names to descriptions
    """
    return {
        "basic": "Basic data processing pipeline template",
        "rag": "Retrieval-Augmented Generation (RAG) pipeline template",
        "ml": "Machine learning training pipeline template",
    }


def create_project(name: str, template: str, path: Path) -> None:
    """Create a new project from template.
    
    Args:
        name: Name of the project
        template: Template to use
        path: Path where to create the project
        
    Raises:
        ValueError: If template is not available
    """
    available_templates = get_available_templates()
    
    if template not in available_templates:
        raise ValueError(f"Unknown template: {template}. Available: {list(available_templates.keys())}")
    
    # Create project directory
    path.mkdir(parents=True, exist_ok=True)
    
    # Create basic directory structure
    (path / "data").mkdir(exist_ok=True)
    (path / "cache").mkdir(exist_ok=True)
    (path / "logs").mkdir(exist_ok=True)
    
    # Generate pipeline.toml based on template
    if template == "basic":
        _create_basic_template(name, path)
    elif template == "rag":
        _create_rag_template(name, path)
    elif template == "ml":
        _create_ml_template(name, path)


def _create_basic_template(name: str, path: Path) -> None:
    """Create basic data processing template."""
    pipeline_config = {
        "pipeline": {
            "name": name,
            "description": "Basic data processing pipeline",
            "version": "1.0.0"
        },
        "steps": [
            {
                "id": "load_data",
                "type": "csv",
                "config": {
                    "file": "data/input.csv",
                    "columns": ["text"]
                }
            },
            {
                "id": "process_data",
                "type": "api_fetch",
                "depends_on": ["load_data"],
                "config": {
                    "url": "https://api.example.com/process",
                    "method": "POST",
                    "response_format": "json"
                }
            },
            {
                "id": "save_results",
                "type": "csv",
                "depends_on": ["process_data"],
                "config": {
                    "output_file": "data/output.csv"
                }
            }
        ]
    }
    
    # Write pipeline.toml using proper TOML serialization
    with open(path / "pipeline.toml", "w") as f:
        toml.dump(pipeline_config, f)
    
    # Create sample data
    sample_data = '''text
"Hello, world!"
"This is a sample text."
"PyFlowKit is awesome!"
'''
    (path / "data" / "input.csv").write_text(sample_data)
    
    # Create README
    readme = f'''# {name}

A basic data processing pipeline created with PyFlowKit.

## Getting Started

1. Install PyFlowKit:
   ```bash
   pip install pyflowkit
   ```

2. Run the pipeline:
   ```bash
   pyflow run
   ```

3. View the DAG:
   ```bash
   pyflow viz
   ```

## Pipeline Steps

- **load_data**: Loads data from `data/input.csv`
- **process_data**: Processes data via API call
- **save_results**: Saves results to `data/output.csv`

## Customization

Edit `pipeline.toml` to customize the pipeline configuration.
'''
    
    (path / "README.md").write_text(readme)


def _create_rag_template(name: str, path: Path) -> None:
    """Create RAG (Retrieval-Augmented Generation) template."""
    # Create pipeline configuration as a dictionary and use toml.dump
    pipeline_config = {
        "pipeline": {
            "name": name,
            "description": "Retrieval-Augmented Generation (RAG) pipeline",
            "version": "1.0.0"
        },
        "steps": [
            {
                "id": "load_documents",
                "type": "csv",
                "config": {
                    "file": "data/documents.csv",
                    "columns": ["title", "content", "source"]
                }
            },
            {
                "id": "generate_embeddings",
                "type": "openai_prompt",
                "depends_on": ["load_documents"],
                "config": {
                    "model": "text-embedding-ada-002",
                    "input_column": "content",
                    "output_column": "embedding"
                }
            },
            {
                "id": "store_vectors",
                "type": "chroma_upsert",
                "depends_on": ["generate_embeddings"],
                "config": {
                    "collection_name": "documents",
                    "persist_directory": "./chroma_db",
                    "text_column": "content",
                    "embedding_column": "embedding",
                    "metadata_columns": ["title", "source"]
                }
            },
            {
                "id": "serve_chat",
                "type": "gradio_serve",
                "depends_on": ["store_vectors"],
                "config": {
                    "interface_type": "chat",
                    "port": 7860,
                    "title": "RAG Chat Assistant",
                    "description": "Chat with your documents using RAG",
                    "system_message": "You are a helpful assistant that answers questions based on the provided documents."
                }
            }
        ]
    }
    
    # Write pipeline.toml using proper TOML serialization
    with open(path / "pipeline.toml", "w") as f:
        toml.dump(pipeline_config, f)
    
    # Create sample documents
    sample_docs = '''title,content,source
"PyFlowKit Introduction","PyFlowKit is a CLI-first data/AI workflow builder that lets you chain pipeline steps.","docs"
"Installation Guide","Install PyFlowKit using pip install pyflowkit. Then create a new project with pyflow new.","docs"
"RAG Systems","Retrieval-Augmented Generation combines information retrieval with text generation for better AI responses.","research"
"Vector Databases","Vector databases store and search high-dimensional embeddings for similarity search applications.","research"
'''
    
    (path / "data" / "documents.csv").write_text(sample_docs)
    
    # Create README
    readme = f'''# {name}

A Retrieval-Augmented Generation (RAG) pipeline created with PyFlowKit.

## Overview

This pipeline creates a RAG system that:
1. Loads documents from CSV
2. Generates embeddings using OpenAI
3. Stores vectors in Chroma database
4. Serves a chat interface with Gradio

## Prerequisites

- OpenAI API key (set `OPENAI_API_KEY` environment variable)
- Install optional dependencies:
  ```bash
  pip install pyflowkit[viz,serve]
  ```

## Getting Started

1. Set your OpenAI API key:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

2. Run the pipeline:
   ```bash
   pyflow run
   ```

3. Open the chat interface:
   ```
   http://localhost:7860
   ```

## Pipeline Steps

- **load_documents**: Loads documents from `data/documents.csv`
- **generate_embeddings**: Creates embeddings using OpenAI
- **store_vectors**: Stores embeddings in Chroma vector database
- **serve_chat**: Serves a chat interface for querying documents

## Customization

- Add your own documents to `data/documents.csv`
- Modify embedding model in `pipeline.toml`
- Customize chat interface settings
'''
    
    (path / "README.md").write_text(readme)


def _create_ml_template(name: str, path: Path) -> None:
    """Create machine learning training template."""
    pipeline_config = {
        "pipeline": {
            "name": name,
            "description": "Machine learning training pipeline",
            "version": "1.0.0"
        },
        "steps": [
            {
                "id": "load_training_data",
                "type": "csv",
                "config": {
                    "file": "data/train.csv",
                    "columns": ["feature1", "feature2", "feature3", "target"]
                }
            },
            {
                "id": "preprocess_data",
                "type": "api_fetch",
                "depends_on": ["load_training_data"],
                "config": {
                    "url": "http://localhost:8080/preprocess",
                    "method": "POST",
                    "response_format": "json"
                }
            },
            {
                "id": "train_model",
                "type": "api_fetch",
                "depends_on": ["preprocess_data"],
                "config": {
                    "url": "http://localhost:8080/train",
                    "method": "POST",
                    "response_format": "json"
                }
            },
            {
                "id": "evaluate_model",
                "type": "api_fetch",
                "depends_on": ["train_model"],
                "config": {
                    "url": "http://localhost:8080/evaluate",
                    "method": "POST",
                    "response_format": "json"
                }
            },
            {
                "id": "save_results",
                "type": "csv",
                "depends_on": ["evaluate_model"],
                "config": {
                    "output_file": "data/results.csv"
                }
            }
        ]
    }
    
    # Write pipeline.toml using proper TOML serialization
    with open(path / "pipeline.toml", "w") as f:
        toml.dump(pipeline_config, f)
    
    # Create sample training data
    sample_data = '''feature1,feature2,feature3,target
1.2,0.8,2.1,0
2.3,1.5,1.8,1
0.9,2.1,3.2,0
3.1,0.6,1.4,1
1.8,1.9,2.7,0
2.7,1.2,1.6,1
'''
    
    (path / "data" / "train.csv").write_text(sample_data)
    
    # Create README
    readme = f'''# {name}

A machine learning training pipeline created with PyFlowKit.

## Overview

This pipeline demonstrates ML workflow automation:
1. Loads training data from CSV
2. Preprocesses data via API
3. Trains a model
4. Evaluates model performance
5. Saves results

## Prerequisites

- ML API server running on localhost:8080
- Install PyFlowKit:
  ```bash
  pip install pyflowkit
  ```

## Getting Started

1. Start your ML API server (example using FastAPI):
   ```python
   # ml_server.py
   from fastapi import FastAPI
   app = FastAPI()
   
   @app.post("/preprocess")
   def preprocess(data: dict):
       # Your preprocessing logic
       return {{"preprocessed": True}}
   
   @app.post("/train")
   def train(data: dict):
       # Your training logic
       return {{"model_id": "model_123", "accuracy": 0.85}}
   
   @app.post("/evaluate")
   def evaluate(data: dict):
       # Your evaluation logic
       return {{"precision": 0.83, "recall": 0.87, "f1": 0.85}}
   ```

2. Run the pipeline:
   ```bash
   pyflow run
   ```

## Pipeline Steps

- **load_training_data**: Loads training data from CSV
- **preprocess_data**: Preprocesses data via API call
- **train_model**: Trains model via API call
- **evaluate_model**: Evaluates model performance
- **save_results**: Saves evaluation results

## Customization

- Replace API endpoints with your ML service
- Add data validation steps
- Include model versioning and deployment steps
'''
    
    (path / "README.md").write_text(readme)
