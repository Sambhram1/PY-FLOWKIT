"""Tests for pipeline configuration and management."""

import pytest
import tempfile
from pathlib import Path

from pyflowkit.engine.pipeline import Pipeline, PipelineMetadata, StepConfig


class TestPipeline:
    """Test cases for Pipeline class."""
    
    def test_pipeline_creation(self):
        """Test creating a pipeline."""
        metadata = PipelineMetadata(
            name="test-pipeline",
            description="A test pipeline",
            version="1.0.0"
        )
        
        steps = [
            StepConfig(
                id="step1",
                type="csv",
                config={"file": "input.csv"}
            ),
            StepConfig(
                id="step2",
                type="api_fetch",
                depends_on=["step1"],
                config={"url": "https://api.example.com"}
            )
        ]
        
        pipeline = Pipeline(pipeline=metadata, steps=steps)
        
        assert pipeline.pipeline.name == "test-pipeline"
        assert len(pipeline.steps) == 2
        assert pipeline.steps[0].id == "step1"
        assert pipeline.steps[1].depends_on == ["step1"]
    
    def test_pipeline_from_toml(self):
        """Test loading pipeline from TOML file."""
        toml_content = '''
[pipeline]
name = "test-pipeline"
description = "A test pipeline"
version = "1.0.0"

[[steps]]
id = "step1"
type = "csv"
config = { file = "input.csv" }

[[steps]]
id = "step2"
type = "api_fetch"
depends_on = ["step1"]
config = { url = "https://api.example.com" }
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.toml', delete=False) as f:
            f.write(toml_content)
            f.flush()
            
            pipeline = Pipeline.from_toml(Path(f.name))
            
            assert pipeline.pipeline.name == "test-pipeline"
            assert len(pipeline.steps) == 2
            assert pipeline.steps[0].id == "step1"
            assert pipeline.steps[1].depends_on == ["step1"]
        
        Path(f.name).unlink()  # Clean up
    
    def test_pipeline_to_toml(self):
        """Test saving pipeline to TOML file."""
        metadata = PipelineMetadata(name="test-pipeline")
        steps = [
            StepConfig(id="step1", type="csv", config={"file": "input.csv"})
        ]
        pipeline = Pipeline(pipeline=metadata, steps=steps)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.toml', delete=False) as f:
            pipeline.to_toml(Path(f.name))
            
            # Load back and verify
            loaded_pipeline = Pipeline.from_toml(Path(f.name))
            assert loaded_pipeline.pipeline.name == "test-pipeline"
            assert len(loaded_pipeline.steps) == 1
        
        Path(f.name).unlink()  # Clean up
    
    def test_get_step(self):
        """Test getting a step by ID."""
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        step = pipeline.get_step("step1")
        assert step is not None
        assert step.id == "step1"
        
        step = pipeline.get_step("nonexistent")
        assert step is None
    
    def test_add_step(self):
        """Test adding a step to the pipeline."""
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=[]
        )
        
        step = StepConfig(id="step1", type="csv", config={})
        pipeline.add_step(step)
        
        assert len(pipeline.steps) == 1
        assert pipeline.steps[0].id == "step1"
    
    def test_add_duplicate_step(self):
        """Test adding a step with duplicate ID."""
        steps = [StepConfig(id="step1", type="csv", config={})]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        duplicate_step = StepConfig(id="step1", type="api_fetch", config={})
        
        with pytest.raises(ValueError, match="already exists"):
            pipeline.add_step(duplicate_step)
    
    def test_remove_step(self):
        """Test removing a step from the pipeline."""
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", depends_on=["step1"], config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        removed = pipeline.remove_step("step1")
        assert removed is True
        assert len(pipeline.steps) == 1
        assert pipeline.steps[0].id == "step2"
        
        # Dependencies should be cleaned up
        assert pipeline.steps[0].depends_on == []
    
    def test_remove_nonexistent_step(self):
        """Test removing a nonexistent step."""
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=[]
        )
        
        removed = pipeline.remove_step("nonexistent")
        assert removed is False
    
    def test_validation(self):
        """Test pipeline validation."""
        # Valid pipeline
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", depends_on=["step1"], config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        errors = pipeline.validate()
        assert len(errors) == 0
        
        # Pipeline with duplicate IDs
        duplicate_steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step1", type="api_fetch", config={})
        ]
        pipeline_with_duplicates = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=duplicate_steps
        )
        
        errors = pipeline_with_duplicates.validate()
        assert len(errors) > 0
        assert any("Duplicate step IDs" in error for error in errors)
        
        # Pipeline with missing dependency
        missing_dep_steps = [
            StepConfig(id="step1", type="csv", depends_on=["nonexistent"], config={})
        ]
        pipeline_missing_dep = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=missing_dep_steps
        )
        
        errors = pipeline_missing_dep.validate()
        assert len(errors) > 0
        assert any("missing step" in error for error in errors)
    
    def test_get_dependencies(self):
        """Test getting step dependencies."""
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", depends_on=["step1"], config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        deps = pipeline.get_dependencies("step2")
        assert deps == ["step1"]
        
        deps = pipeline.get_dependencies("step1")
        assert deps == []
    
    def test_get_dependents(self):
        """Test getting step dependents."""
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", depends_on=["step1"], config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        dependents = pipeline.get_dependents("step1")
        assert dependents == ["step2"]
        
        dependents = pipeline.get_dependents("step2")
        assert dependents == []
    
    def test_pipeline_len_and_contains(self):
        """Test pipeline length and contains operations."""
        steps = [
            StepConfig(id="step1", type="csv", config={}),
            StepConfig(id="step2", type="api_fetch", config={})
        ]
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test"),
            steps=steps
        )
        
        assert len(pipeline) == 2
        assert "step1" in pipeline
        assert "step2" in pipeline
        assert "nonexistent" not in pipeline
    
    def test_pipeline_repr(self):
        """Test pipeline string representation."""
        pipeline = Pipeline(
            pipeline=PipelineMetadata(name="test-pipeline"),
            steps=[StepConfig(id="step1", type="csv", config={})]
        )
        
        repr_str = repr(pipeline)
        assert "test-pipeline" in repr_str
        assert "steps=1" in repr_str
