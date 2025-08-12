"""Step registry for managing available step types."""

import sys
from typing import Any, Dict, Type

if sys.version_info >= (3, 10):
    from importlib.metadata import entry_points
else:
    from importlib_metadata import entry_points

from pyflowkit.engine.step import Step, get_available_steps, register_step
from pyflowkit.engine.pipeline import StepConfig


def load_builtin_steps() -> None:
    """Load all built-in step types."""
    # Import built-in steps to register them
    try:
        from pyflowkit.steps import csv, api_fetch, openai_prompt, chroma_upsert, gradio_serve
        
        # Register built-in steps
        register_step("csv", csv.CSVStep)
        register_step("api_fetch", api_fetch.APIFetchStep)
        register_step("openai_prompt", openai_prompt.OpenAIPromptStep)
        register_step("chroma_upsert", chroma_upsert.ChromaUpsertStep)
        register_step("gradio_serve", gradio_serve.GradioServeStep)
        
    except ImportError as e:
        # Built-in steps not available, continue
        pass


def load_plugin_steps() -> None:
    """Load step types from entry points."""
    try:
        eps = entry_points(group="pyflowkit.steps")
        for ep in eps:
            try:
                step_class = ep.load()
                register_step(ep.name, step_class)
            except Exception as e:
                # Log error but continue loading other steps
                print(f"Warning: Failed to load step plugin '{ep.name}': {e}")
    except Exception:
        # Entry points not available or failed to load
        pass


def get_available_step_types() -> Dict[str, Type[Step[Any]]]:
    """Get all available step types.
    
    Returns:
        Dictionary mapping step type names to step classes
    """
    # Ensure steps are loaded
    load_builtin_steps()
    load_plugin_steps()
    
    return get_available_steps()


def create_step_from_config(step_config: StepConfig) -> Step[Any]:
    """Create a step instance from configuration.
    
    Args:
        step_config: Step configuration
        
    Returns:
        Step instance
        
    Raises:
        ValueError: If step type is not available
    """
    available_steps = get_available_step_types()
    
    if step_config.type not in available_steps:
        raise ValueError(f"Unknown step type: {step_config.type}")
    
    step_class = available_steps[step_config.type]
    
    # Create step configuration instance
    config_class = step_class.__orig_bases__[0].__args__[0]  # type: ignore
    config_instance = config_class(**step_config.config)
    
    return step_class(
        step_id=step_config.id,
        config=config_instance,
        depends_on=step_config.depends_on,
    )


def get_step_info(step_type: str) -> Dict[str, Any]:
    """Get information about a specific step type.
    
    Args:
        step_type: Name of the step type
        
    Returns:
        Dictionary with step information
        
    Raises:
        ValueError: If step type is not available
    """
    available_steps = get_available_step_types()
    
    if step_type not in available_steps:
        raise ValueError(f"Unknown step type: {step_type}")
    
    step_class = available_steps[step_type]
    
    # Extract configuration schema
    config_class = step_class.__orig_bases__[0].__args__[0]  # type: ignore
    config_schema = config_class.model_json_schema()
    
    return {
        "name": step_type,
        "class": step_class.__name__,
        "module": step_class.__module__,
        "docstring": step_class.__doc__,
        "config_schema": config_schema,
    }


def list_step_types() -> list[str]:
    """List all available step type names.
    
    Returns:
        List of step type names
    """
    return list(get_available_step_types().keys())


# Initialize step registry on import
load_builtin_steps()
load_plugin_steps()
