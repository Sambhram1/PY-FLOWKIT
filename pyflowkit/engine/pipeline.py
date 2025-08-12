"""Pipeline configuration and management."""

from pathlib import Path
from typing import Any, Dict, List, Optional

import toml
from pydantic import BaseModel, Field


class StepConfig(BaseModel):
    """Configuration for a single pipeline step."""
    
    id: str = Field(..., description="Unique identifier for the step")
    type: str = Field(..., description="Type of step (e.g., 'csv', 'api_fetch')")
    depends_on: List[str] = Field(default_factory=list, description="List of step IDs this step depends on")
    config: Dict[str, Any] = Field(default_factory=dict, description="Step-specific configuration")


class PipelineMetadata(BaseModel):
    """Metadata for the pipeline."""
    
    name: str = Field(..., description="Name of the pipeline")
    description: Optional[str] = Field(None, description="Description of the pipeline")
    version: str = Field("1.0.0", description="Version of the pipeline")
    author: Optional[str] = Field(None, description="Author of the pipeline")


class Pipeline(BaseModel):
    """Pipeline configuration model."""
    
    pipeline: PipelineMetadata = Field(..., description="Pipeline metadata")
    steps: List[StepConfig] = Field(..., description="List of pipeline steps")

    @classmethod
    def from_toml(cls, config_path: Path) -> "Pipeline":
        """Load pipeline configuration from TOML file.
        
        Args:
            config_path: Path to the TOML configuration file
            
        Returns:
            Pipeline instance
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config is invalid
        """
        if not config_path.exists():
            raise FileNotFoundError(f"Pipeline config not found: {config_path}")
        
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config_data = toml.load(f)
            
            return cls(**config_data)
            
        except Exception as e:
            raise ValueError(f"Invalid pipeline configuration: {e}") from e

    def to_toml(self, config_path: Path) -> None:
        """Save pipeline configuration to TOML file.
        
        Args:
            config_path: Path to save the TOML configuration file
        """
        config_data = self.model_dump()
        
        with open(config_path, "w", encoding="utf-8") as f:
            toml.dump(config_data, f)

    def get_step(self, step_id: str) -> Optional[StepConfig]:
        """Get a step configuration by ID.
        
        Args:
            step_id: ID of the step to retrieve
            
        Returns:
            Step configuration or None if not found
        """
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def add_step(self, step: StepConfig) -> None:
        """Add a step to the pipeline.
        
        Args:
            step: Step configuration to add
            
        Raises:
            ValueError: If step ID already exists
        """
        if self.get_step(step.id):
            raise ValueError(f"Step with ID '{step.id}' already exists")
        
        self.steps.append(step)

    def remove_step(self, step_id: str) -> bool:
        """Remove a step from the pipeline.
        
        Args:
            step_id: ID of the step to remove
            
        Returns:
            True if step was removed, False if not found
        """
        for i, step in enumerate(self.steps):
            if step.id == step_id:
                # Remove the step
                del self.steps[i]
                
                # Remove this step from any dependencies
                for remaining_step in self.steps:
                    if step_id in remaining_step.depends_on:
                        remaining_step.depends_on.remove(step_id)
                
                return True
        
        return False

    def validate(self) -> List[str]:
        """Validate the pipeline configuration.
        
        Returns:
            List of validation errors, empty if valid
        """
        errors = []
        
        # Check for duplicate step IDs
        step_ids = [step.id for step in self.steps]
        if len(step_ids) != len(set(step_ids)):
            duplicates = [id for id in step_ids if step_ids.count(id) > 1]
            errors.append(f"Duplicate step IDs: {set(duplicates)}")
        
        # Check for missing dependencies
        step_id_set = set(step_ids)
        for step in self.steps:
            for dep in step.depends_on:
                if dep not in step_id_set:
                    errors.append(f"Step '{step.id}' depends on missing step '{dep}'")
        
        # Check for empty pipeline
        if not self.steps:
            errors.append("Pipeline has no steps")
        
        return errors

    def get_dependencies(self, step_id: str) -> List[str]:
        """Get all dependencies for a step.
        
        Args:
            step_id: ID of the step
            
        Returns:
            List of dependency step IDs
        """
        step = self.get_step(step_id)
        return step.depends_on if step else []

    def get_dependents(self, step_id: str) -> List[str]:
        """Get all steps that depend on the given step.
        
        Args:
            step_id: ID of the step
            
        Returns:
            List of dependent step IDs
        """
        dependents = []
        for step in self.steps:
            if step_id in step.depends_on:
                dependents.append(step.id)
        return dependents

    def to_dict(self) -> Dict[str, Any]:
        """Convert pipeline to dictionary representation.
        
        Returns:
            Dictionary representation of the pipeline
        """
        return self.model_dump()

    def __len__(self) -> int:
        """Return the number of steps in the pipeline."""
        return len(self.steps)

    def __contains__(self, step_id: str) -> bool:
        """Check if a step ID exists in the pipeline."""
        return any(step.id == step_id for step in self.steps)

    def __repr__(self) -> str:
        """String representation of the pipeline."""
        return f"Pipeline(name='{self.pipeline.name}', steps={len(self.steps)})"
