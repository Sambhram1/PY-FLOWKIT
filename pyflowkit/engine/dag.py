"""DAG (Directed Acyclic Graph) implementation for PyFlowKit."""

from typing import Any, Dict, List, Set

from pyflowkit.engine.step import Step


class DAGValidationError(Exception):
    """Exception raised when DAG validation fails."""
    pass


class DAG:
    """Directed Acyclic Graph for pipeline execution.
    
    Manages the execution order and dependencies between pipeline steps.
    """

    def __init__(self, steps: List[Step[Any]]) -> None:
        """Initialize the DAG.
        
        Args:
            steps: List of pipeline steps
            
        Raises:
            DAGValidationError: If the DAG is invalid
        """
        self.steps = steps
        self._step_map = {step.id: step for step in steps}
        
        # Validate the DAG on creation
        validation_errors = self.validate()
        if validation_errors:
            raise DAGValidationError(f"Invalid DAG: {'; '.join(validation_errors)}")

    @classmethod
    def from_pipeline(cls, pipeline: "Pipeline") -> "DAG":
        """Create a DAG from a pipeline configuration.
        
        Args:
            pipeline: Pipeline configuration
            
        Returns:
            DAG instance
        """
        from pyflowkit.engine.step_registry import create_step_from_config
        
        steps = []
        for step_config in pipeline.steps:
            step = create_step_from_config(step_config)
            steps.append(step)
        
        return cls(steps)

    def validate(self) -> List[str]:
        """Validate the DAG for correctness.
        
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
        for step in self.steps:
            for dep in step.depends_on:
                if dep not in self._step_map:
                    errors.append(f"Step '{step.id}' depends on missing step '{dep}'")
        
        # Check for cycles
        if self._has_cycles():
            errors.append("DAG contains cycles")
        
        # Validate individual step configurations
        for step in self.steps:
            step_errors = step.validate_config()
            for error in step_errors:
                errors.append(f"Step '{step.id}': {error}")
        
        return errors

    def _has_cycles(self) -> bool:
        """Check if the DAG contains cycles using DFS.
        
        Returns:
            True if cycles are found, False otherwise
        """
        # White: unvisited, Gray: visiting, Black: visited
        color = {step.id: "white" for step in self.steps}
        
        def dfs(node_id: str) -> bool:
            if color[node_id] == "gray":
                return True  # Back edge found, cycle detected
            if color[node_id] == "black":
                return False  # Already processed
            
            color[node_id] = "gray"
            
            # Visit all dependencies
            step = self._step_map[node_id]
            for dep in step.depends_on:
                if dep in color and dfs(dep):
                    return True
            
            color[node_id] = "black"
            return False
        
        # Check each unvisited node
        for step_id in color:
            if color[step_id] == "white" and dfs(step_id):
                return True
        
        return False

    def get_execution_order(self) -> List[Step[Any]]:
        """Get steps in topological order for execution.
        
        Returns:
            List of steps in execution order
            
        Raises:
            DAGValidationError: If the DAG is invalid
        """
        # Kahn's algorithm for topological sorting
        in_degree = {step.id: 0 for step in self.steps}
        
        # Calculate in-degrees
        for step in self.steps:
            for dep in step.depends_on:
                if dep in in_degree:
                    in_degree[step.id] += 1
        
        # Start with nodes having no dependencies
        queue = [step_id for step_id, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            # Remove a node with no incoming edges
            current_id = queue.pop(0)
            current_step = self._step_map[current_id]
            result.append(current_step)
            
            # For each step that depends on current step
            for step in self.steps:
                if current_id in step.depends_on:
                    in_degree[step.id] -= 1
                    if in_degree[step.id] == 0:
                        queue.append(step.id)
        
        # Check if all nodes were processed
        if len(result) != len(self.steps):
            raise DAGValidationError("Cannot determine execution order - DAG may contain cycles")
        
        return result

    def get_step(self, step_id: str) -> Step[Any] | None:
        """Get a step by ID.
        
        Args:
            step_id: ID of the step to retrieve
            
        Returns:
            Step instance or None if not found
        """
        return self._step_map.get(step_id)

    def get_dependencies(self, step_id: str) -> List[Step[Any]]:
        """Get all dependencies for a step.
        
        Args:
            step_id: ID of the step
            
        Returns:
            List of dependency steps
        """
        step = self._step_map.get(step_id)
        if not step:
            return []
        
        return [self._step_map[dep] for dep in step.depends_on if dep in self._step_map]

    def get_dependents(self, step_id: str) -> List[Step[Any]]:
        """Get all steps that depend on the given step.
        
        Args:
            step_id: ID of the step
            
        Returns:
            List of dependent steps
        """
        dependents = []
        for step in self.steps:
            if step_id in step.depends_on:
                dependents.append(step)
        return dependents

    def get_root_steps(self) -> List[Step[Any]]:
        """Get steps with no dependencies (root nodes).
        
        Returns:
            List of root steps
        """
        return [step for step in self.steps if not step.depends_on]

    def get_leaf_steps(self) -> List[Step[Any]]:
        """Get steps with no dependents (leaf nodes).
        
        Returns:
            List of leaf steps
        """
        all_dependencies = set()
        for step in self.steps:
            all_dependencies.update(step.depends_on)
        
        return [step for step in self.steps if step.id not in all_dependencies]

    def subgraph(self, step_ids: Set[str]) -> "DAG":
        """Create a subgraph containing only the specified steps.
        
        Args:
            step_ids: Set of step IDs to include
            
        Returns:
            New DAG containing only the specified steps
            
        Raises:
            DAGValidationError: If any step ID is not found
        """
        missing_steps = step_ids - set(self._step_map.keys())
        if missing_steps:
            raise DAGValidationError(f"Steps not found: {missing_steps}")
        
        # Filter steps and update dependencies
        filtered_steps = []
        for step in self.steps:
            if step.id in step_ids:
                # Only keep dependencies that are also in the subgraph
                filtered_deps = [dep for dep in step.depends_on if dep in step_ids]
                # Create a new step instance with filtered dependencies
                new_step = step.__class__(step.id, step.config, filtered_deps)
                filtered_steps.append(new_step)
        
        return DAG(filtered_steps)

    def to_dict(self) -> Dict[str, Any]:
        """Convert DAG to dictionary representation.
        
        Returns:
            Dictionary representation of the DAG
        """
        return {
            "steps": [
                {
                    "id": step.id,
                    "type": step.type,
                    "depends_on": step.depends_on,
                    "config": step.config.model_dump(),
                }
                for step in self.steps
            ]
        }

    def __len__(self) -> int:
        """Return the number of steps in the DAG."""
        return len(self.steps)

    def __contains__(self, step_id: str) -> bool:
        """Check if a step ID exists in the DAG."""
        return step_id in self._step_map

    def __repr__(self) -> str:
        """String representation of the DAG."""
        return f"DAG(steps={len(self.steps)})"
