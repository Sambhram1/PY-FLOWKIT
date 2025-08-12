"""Interactive utilities for PyFlowKit CLI."""

from pathlib import Path
from typing import Any, Dict

import toml
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.table import Table

from pyflowkit.engine.step_registry import get_available_step_types, get_step_info

console = Console()


def add_step_interactive(step_type: str) -> None:
    """Interactively add a step to the pipeline.
    
    Args:
        step_type: Type of step to add
    """
    console.print(f"🔧 Adding {step_type} step to pipeline", style="bold blue")
    
    # Get step information
    try:
        step_info = get_step_info(step_type)
        config_schema = step_info["config_schema"]
    except ValueError as e:
        console.print(f"❌ {e}", style="red")
        return
    
    # Prompt for step ID
    step_id = Prompt.ask("Step ID", default=f"{step_type}_step")
    
    # Check if step already exists
    if Path("pipeline.toml").exists():
        with open("pipeline.toml", "r") as f:
            pipeline_config = toml.load(f)
        
        existing_ids = [step["id"] for step in pipeline_config.get("steps", [])]
        if step_id in existing_ids:
            console.print(f"❌ Step ID '{step_id}' already exists", style="red")
            return
    
    # Prompt for dependencies
    dependencies = _prompt_for_dependencies(existing_ids if Path("pipeline.toml").exists() else [])
    
    # Prompt for configuration
    config = _prompt_for_config(config_schema)
    
    # Create step configuration
    step_config = {
        "id": step_id,
        "type": step_type,
        "config": config
    }
    
    if dependencies:
        step_config["depends_on"] = dependencies
    
    # Add to pipeline.toml
    _add_step_to_pipeline(step_config)
    
    console.print(f"✅ Added {step_type} step '{step_id}' to pipeline", style="green")


def _prompt_for_dependencies(existing_steps: list[str]) -> list[str]:
    """Prompt user for step dependencies.
    
    Args:
        existing_steps: List of existing step IDs
        
    Returns:
        List of dependency step IDs
    """
    if not existing_steps:
        return []
    
    console.print("\n📋 Available steps for dependencies:")
    table = Table()
    table.add_column("Index", style="cyan")
    table.add_column("Step ID", style="magenta")
    
    for i, step_id in enumerate(existing_steps):
        table.add_row(str(i), step_id)
    
    console.print(table)
    
    if not Confirm.ask("Does this step depend on any existing steps?"):
        return []
    
    dependencies = []
    while True:
        dep_input = Prompt.ask(
            "Enter step index or ID (or 'done' to finish)",
            default="done"
        )
        
        if dep_input.lower() == "done":
            break
        
        # Try to parse as index
        try:
            index = int(dep_input)
            if 0 <= index < len(existing_steps):
                dep_id = existing_steps[index]
                if dep_id not in dependencies:
                    dependencies.append(dep_id)
                    console.print(f"Added dependency: {dep_id}", style="green")
                else:
                    console.print(f"Dependency {dep_id} already added", style="yellow")
            else:
                console.print("Invalid index", style="red")
        except ValueError:
            # Try as step ID
            if dep_input in existing_steps:
                if dep_input not in dependencies:
                    dependencies.append(dep_input)
                    console.print(f"Added dependency: {dep_input}", style="green")
                else:
                    console.print(f"Dependency {dep_input} already added", style="yellow")
            else:
                console.print("Step ID not found", style="red")
    
    return dependencies


def _prompt_for_config(config_schema: Dict[str, Any]) -> Dict[str, Any]:
    """Prompt user for step configuration.
    
    Args:
        config_schema: JSON schema for the configuration
        
    Returns:
        Configuration dictionary
    """
    console.print("\n⚙️ Step Configuration:")
    
    config = {}
    properties = config_schema.get("properties", {})
    required = config_schema.get("required", [])
    
    for prop_name, prop_schema in properties.items():
        prop_type = prop_schema.get("type", "string")
        description = prop_schema.get("description", "")
        default = prop_schema.get("default")
        
        # Skip internal properties
        if prop_name in ["model_config"]:
            continue
        
        # Format prompt
        prompt_text = f"{prop_name}"
        if description:
            prompt_text += f" ({description})"
        
        is_required = prop_name in required
        
        if prop_type == "boolean":
            value = Confirm.ask(prompt_text, default=default if default is not None else False)
        elif prop_type == "integer":
            while True:
                try:
                    value_str = Prompt.ask(
                        prompt_text,
                        default=str(default) if default is not None else ("" if is_required else None)
                    )
                    if value_str == "" and not is_required:
                        value = None
                        break
                    value = int(value_str)
                    break
                except ValueError:
                    console.print("Please enter a valid integer", style="red")
        elif prop_type == "number":
            while True:
                try:
                    value_str = Prompt.ask(
                        prompt_text,
                        default=str(default) if default is not None else ("" if is_required else None)
                    )
                    if value_str == "" and not is_required:
                        value = None
                        break
                    value = float(value_str)
                    break
                except ValueError:
                    console.print("Please enter a valid number", style="red")
        elif prop_type == "array":
            value_str = Prompt.ask(
                prompt_text + " (comma-separated)",
                default="" if not is_required else None
            )
            if value_str.strip():
                value = [item.strip() for item in value_str.split(",")]
            else:
                value = [] if is_required else None
        else:  # string
            value = Prompt.ask(
                prompt_text,
                default=default if default is not None else ("" if is_required else None)
            )
            if value == "" and not is_required:
                value = None
        
        # Only add non-None values
        if value is not None:
            config[prop_name] = value
    
    return config


def _add_step_to_pipeline(step_config: Dict[str, Any]) -> None:
    """Add step configuration to pipeline.toml.
    
    Args:
        step_config: Step configuration to add
    """
    pipeline_file = Path("pipeline.toml")
    
    if pipeline_file.exists():
        with open(pipeline_file, "r") as f:
            pipeline_data = toml.load(f)
    else:
        # Create new pipeline file
        pipeline_data = {
            "pipeline": {
                "name": "new-pipeline",
                "description": "Generated pipeline",
                "version": "1.0.0"
            },
            "steps": []
        }
    
    # Add the new step
    pipeline_data["steps"].append(step_config)
    
    # Save back to file
    with open(pipeline_file, "w") as f:
        toml.dump(pipeline_data, f)


def list_available_steps() -> None:
    """List all available step types."""
    console.print("📦 Available Step Types:", style="bold")
    
    available_steps = get_available_step_types()
    
    table = Table()
    table.add_column("Type", style="cyan")
    table.add_column("Class", style="magenta")
    table.add_column("Module", style="dim")
    
    for step_type, step_class in available_steps.items():
        table.add_row(
            step_type,
            step_class.__name__,
            step_class.__module__
        )
    
    console.print(table)


def show_step_info(step_type: str) -> None:
    """Show detailed information about a step type.
    
    Args:
        step_type: Name of the step type
    """
    try:
        step_info = get_step_info(step_type)
        
        console.print(f"📋 Step Type: {step_type}", style="bold blue")
        console.print(f"Class: {step_info['class']}")
        console.print(f"Module: {step_info['module']}")
        
        if step_info['docstring']:
            console.print(f"\nDescription:")
            console.print(step_info['docstring'])
        
        # Show configuration schema
        config_schema = step_info['config_schema']
        properties = config_schema.get('properties', {})
        required = config_schema.get('required', [])
        
        if properties:
            console.print(f"\n⚙️ Configuration Options:", style="bold")
            
            table = Table()
            table.add_column("Property", style="cyan")
            table.add_column("Type", style="magenta")
            table.add_column("Required", style="yellow")
            table.add_column("Description")
            
            for prop_name, prop_schema in properties.items():
                if prop_name == "model_config":
                    continue
                
                prop_type = prop_schema.get('type', 'string')
                is_required = "Yes" if prop_name in required else "No"
                description = prop_schema.get('description', '')
                
                table.add_row(prop_name, prop_type, is_required, description)
            
            console.print(table)
        
    except ValueError as e:
        console.print(f"❌ {e}", style="red")
