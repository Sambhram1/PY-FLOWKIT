"""Tests for the Step base class and step registry."""

import pytest
from unittest.mock import Mock, patch

from pyflowkit.engine.step import Step, StepConfig, StepExecutionError
from pyflowkit.engine.step_registry import (
    get_available_step_types,
    create_step_from_config,
    get_step_info,
)
from pyflowkit.engine.pipeline import StepConfig as PipelineStepConfig


class MockStepConfig(StepConfig):
    """Mock step configuration for testing."""
    value: int = 1
    name: str = "test"


class MockStep(Step[MockStepConfig]):
    """Mock step for testing."""
    
    def execute(self, inputs):
        return {"result": self.config.value * 2}


class TestStep:
    """Test cases for Step base class."""
    
    def test_step_creation(self):
        """Test creating a step instance."""
        config = MockStepConfig(value=5, name="test")
        step = MockStep("test_step", config, depends_on=["dep1"])
        
        assert step.id == "test_step"
        assert step.config == config
        assert step.depends_on == ["dep1"]
        assert step.type == "mock"  # Derived from class name
    
    def test_step_execution(self):
        """Test step execution."""
        config = MockStepConfig(value=5, name="test")
        step = MockStep("test_step", config)
        
        result = step.execute({})
        assert result == {"result": 10}
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        config = MockStepConfig(value=5, name="test")
        step = MockStep("test_step", config)
        
        inputs = {"input1": "value1"}
        cache_key1 = step.get_cache_key(inputs)
        cache_key2 = step.get_cache_key(inputs)
        
        # Same inputs should produce same cache key
        assert cache_key1 == cache_key2
        
        # Different inputs should produce different cache key
        different_inputs = {"input1": "value2"}
        cache_key3 = step.get_cache_key(different_inputs)
        assert cache_key1 != cache_key3
    
    def test_config_validation(self):
        """Test step configuration validation."""
        config = MockStepConfig(value=5, name="test")
        step = MockStep("test_step", config)
        
        errors = step.validate_config()
        assert len(errors) == 0
    
    def test_step_repr(self):
        """Test step string representation."""
        config = MockStepConfig(value=5, name="test")
        step = MockStep("test_step", config, depends_on=["dep1"])
        
        repr_str = repr(step)
        assert "test_step" in repr_str
        assert "dep1" in repr_str


class TestStepRegistry:
    """Test cases for step registry functionality."""
    
    @patch('pyflowkit.engine.step_registry.get_available_steps')
    def test_get_available_step_types(self, mock_get_steps):
        """Test getting available step types."""
        mock_get_steps.return_value = {
            "mock": MockStep,
            "test": MockStep,
        }
        
        step_types = get_available_step_types()
        assert "mock" in step_types
        assert "test" in step_types
    
    @patch('pyflowkit.engine.step_registry.get_available_step_types')
    def test_create_step_from_config(self, mock_get_types):
        """Test creating step from configuration."""
        mock_get_types.return_value = {"mock": MockStep}
        
        step_config = PipelineStepConfig(
            id="test_step",
            type="mock",
            config={"value": 10, "name": "test"}
        )
        
        step = create_step_from_config(step_config)
        
        assert isinstance(step, MockStep)
        assert step.id == "test_step"
        assert step.config.value == 10
        assert step.config.name == "test"
    
    @patch('pyflowkit.engine.step_registry.get_available_step_types')
    def test_create_step_unknown_type(self, mock_get_types):
        """Test creating step with unknown type."""
        mock_get_types.return_value = {"mock": MockStep}
        
        step_config = PipelineStepConfig(
            id="test_step",
            type="unknown",
            config={}
        )
        
        with pytest.raises(ValueError, match="Unknown step type"):
            create_step_from_config(step_config)
    
    @patch('pyflowkit.engine.step_registry.get_available_step_types')
    def test_get_step_info(self, mock_get_types):
        """Test getting step information."""
        mock_get_types.return_value = {"mock": MockStep}
        
        step_info = get_step_info("mock")
        
        assert step_info["name"] == "mock"
        assert step_info["class"] == "MockStep"
        assert "config_schema" in step_info
    
    @patch('pyflowkit.engine.step_registry.get_available_step_types')
    def test_get_step_info_unknown(self, mock_get_types):
        """Test getting info for unknown step type."""
        mock_get_types.return_value = {"mock": MockStep}
        
        with pytest.raises(ValueError, match="Unknown step type"):
            get_step_info("unknown")


class TestStepExecutionError:
    """Test cases for StepExecutionError."""
    
    def test_step_execution_error(self):
        """Test step execution error creation."""
        original_error = ValueError("Original error")
        step_error = StepExecutionError("step1", "Step failed", original_error)
        
        assert step_error.step_id == "step1"
        assert step_error.cause == original_error
        assert "step1" in str(step_error)
        assert "Step failed" in str(step_error)
