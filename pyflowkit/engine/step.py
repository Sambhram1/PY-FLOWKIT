"""Step base classes and configuration for PyFlowKit."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, TypeVar

from pydantic import BaseModel, Field


class StepConfig(BaseModel):
    """Base configuration class for pipeline steps."""
    
    model_config = {"extra": "forbid"}


T = TypeVar("T", bound=StepConfig)


class Step(ABC, Generic[T]):
    """Abstract base class for pipeline steps.
    
    Each step represents a single operation in a data processing pipeline.
    Steps can have dependencies on other steps and produce outputs that can
    be consumed by downstream steps.
    """

    def __init__(self, step_id: str, config: T, depends_on: list[str] | None = None):
        """Initialize a step.
        
        Args:
            step_id: Unique identifier for this step
            config: Step-specific configuration
            depends_on: List of step IDs this step depends on
        """
        self.id = step_id
        self.config = config
        self.depends_on = depends_on or []
        self.type = self.__class__.__name__.lower().replace("step", "")

    @abstractmethod
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the step with given inputs.
        
        Args:
            inputs: Dictionary of inputs from upstream steps
            
        Returns:
            Dictionary of outputs for downstream steps
            
        Raises:
            StepExecutionError: If step execution fails
        """
        pass

    def validate_config(self) -> list[str]:
        """Validate step configuration.
        
        Returns:
            List of validation errors, empty if valid
        """
        try:
            self.config.model_validate(self.config.model_dump())
            return []
        except Exception as e:
            return [str(e)]

    def get_cache_key(self, inputs: Dict[str, Any]) -> str:
        """Generate cache key for this step execution.
        
        Args:
            inputs: Input data for the step
            
        Returns:
            Cache key string
        """
        import hashlib
        import json
        
        # Combine config and inputs for cache key
        cache_data = {
            "config": self.config.model_dump(),
            "inputs": inputs,
            "step_type": self.type,
        }
        
        # Create deterministic hash
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.sha256(cache_str.encode()).hexdigest()

    def __repr__(self) -> str:
        """String representation of the step."""
        deps = f", depends_on={self.depends_on}" if self.depends_on else ""
        return f"{self.__class__.__name__}(id='{self.id}'{deps})"


class StepExecutionError(Exception):
    """Exception raised when step execution fails."""
    
    def __init__(self, step_id: str, message: str, cause: Exception | None = None):
        """Initialize exception.
        
        Args:
            step_id: ID of the step that failed
            message: Error message
            cause: Original exception that caused the failure
        """
        self.step_id = step_id
        self.cause = cause
        super().__init__(f"Step '{step_id}' failed: {message}")


class StepRegistry:
    """Registry for available step types."""
    
    def __init__(self) -> None:
        """Initialize the registry."""
        self._steps: Dict[str, type[Step[Any]]] = {}
    
    def register(self, name: str, step_class: type[Step[Any]]) -> None:
        """Register a step class.
        
        Args:
            name: Name to register the step under
            step_class: Step class to register
        """
        self._steps[name] = step_class
    
    def get(self, name: str) -> type[Step[Any]] | None:
        """Get a step class by name.
        
        Args:
            name: Name of the step
            
        Returns:
            Step class or None if not found
        """
        return self._steps.get(name)
    
    def list_available(self) -> list[str]:
        """List all available step names.
        
        Returns:
            List of registered step names
        """
        return list(self._steps.keys())


# Global step registry instance
_registry = StepRegistry()


def register_step(name: str, step_class: type[Step[Any]]) -> None:
    """Register a step class globally.
    
    Args:
        name: Name to register the step under
        step_class: Step class to register
    """
    _registry.register(name, step_class)


def get_step_class(name: str) -> type[Step[Any]] | None:
    """Get a step class by name.
    
    Args:
        name: Name of the step
        
    Returns:
        Step class or None if not found
    """
    return _registry.get(name)


def get_available_steps() -> Dict[str, type[Step[Any]]]:
    """Get all available step classes.
    
    Returns:
        Dictionary mapping step names to step classes
    """
    return dict(_registry._steps)
