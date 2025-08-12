"""Pipeline runner for executing DAGs."""

import time
from pathlib import Path
from typing import Any, Dict, Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from pyflowkit.engine.cache import CacheManager
from pyflowkit.engine.dag import DAG
from pyflowkit.engine.pipeline import Pipeline
from pyflowkit.engine.step import StepExecutionError

console = Console()


class PipelineRunner:
    """Executes pipeline DAGs with caching and progress tracking."""

    def __init__(self, config_path: Path, cache_dir: Optional[Path] = None):
        """Initialize the pipeline runner.
        
        Args:
            config_path: Path to the pipeline configuration file
            cache_dir: Directory for cache files (default: ./cache)
        """
        self.config_path = config_path
        self.pipeline = Pipeline.from_toml(config_path)
        self.dag = DAG.from_pipeline(self.pipeline)
        self.cache = CacheManager(cache_dir or Path("cache"))
        self.execution_results: Dict[str, Dict[str, Any]] = {}

    def run(self) -> Dict[str, Dict[str, Any]]:
        """Execute the entire pipeline.
        
        Returns:
            Dictionary mapping step IDs to their outputs
            
        Raises:
            StepExecutionError: If any step fails
        """
        console.print(f"🚀 Starting pipeline: {self.pipeline.pipeline.name}", style="bold blue")
        
        execution_order = self.dag.get_execution_order()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            
            for step in execution_order:
                task = progress.add_task(f"Executing {step.id}...", total=None)
                
                try:
                    result = self._execute_step(step)
                    self.execution_results[step.id] = result
                    
                    progress.update(task, description=f"✅ {step.id} completed")
                    
                except Exception as e:
                    progress.update(task, description=f"❌ {step.id} failed")
                    raise StepExecutionError(step.id, str(e), e) from e
        
        console.print("✅ Pipeline completed successfully!", style="bold green")
        return self.execution_results

    def run_step(self, step_id: str) -> Dict[str, Any]:
        """Execute a specific step and its dependencies.
        
        Args:
            step_id: ID of the step to execute
            
        Returns:
            Output from the specified step
            
        Raises:
            ValueError: If step ID is not found
            StepExecutionError: If step execution fails
        """
        step = self.dag.get_step(step_id)
        if not step:
            raise ValueError(f"Step '{step_id}' not found in pipeline")
        
        console.print(f"🎯 Running step: {step_id}", style="bold blue")
        
        # Get all dependencies that need to be executed
        dependencies = self._get_step_dependencies_recursive(step_id)
        execution_order = [s for s in self.dag.get_execution_order() 
                          if s.id in dependencies or s.id == step_id]
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            
            for step_to_run in execution_order:
                task = progress.add_task(f"Executing {step_to_run.id}...", total=None)
                
                try:
                    result = self._execute_step(step_to_run)
                    self.execution_results[step_to_run.id] = result
                    
                    progress.update(task, description=f"✅ {step_to_run.id} completed")
                    
                except Exception as e:
                    progress.update(task, description=f"❌ {step_to_run.id} failed")
                    raise StepExecutionError(step_to_run.id, str(e), e) from e
        
        return self.execution_results[step_id]

    def run_with_watch(self) -> None:
        """Run pipeline with file watching for hot reload."""
        console.print("🔄 File watching not yet implemented", style="yellow")
        # TODO: Implement file watching with watchdog
        self.run()

    def _execute_step(self, step) -> Dict[str, Any]:
        """Execute a single step with caching.
        
        Args:
            step: Step to execute
            
        Returns:
            Step outputs
        """
        # Collect inputs from dependencies
        inputs = {}
        for dep_id in step.depends_on:
            if dep_id in self.execution_results:
                inputs[dep_id] = self.execution_results[dep_id]
            else:
                raise StepExecutionError(
                    step.id, 
                    f"Dependency '{dep_id}' has not been executed"
                )
        
        # Check cache first
        cache_key = step.get_cache_key(inputs)
        cached_result = self.cache.get(cache_key)
        
        if cached_result is not None:
            console.print(f"📦 Using cached result for {step.id}", style="dim")
            return cached_result
        
        # Execute step
        start_time = time.time()
        result = step.execute(inputs)
        execution_time = time.time() - start_time
        
        # Cache the result
        self.cache.put(
            cache_key=cache_key,
            step_id=step.id,
            step_type=step.type,
            inputs=inputs,
            config=step.config.model_dump(),
            outputs=result,
        )
        
        console.print(
            f"⚡ {step.id} executed in {execution_time:.2f}s", 
            style="dim"
        )
        
        return result

    def _get_step_dependencies_recursive(self, step_id: str) -> set[str]:
        """Get all dependencies of a step recursively.
        
        Args:
            step_id: ID of the step
            
        Returns:
            Set of all dependency step IDs
        """
        dependencies = set()
        step = self.dag.get_step(step_id)
        
        if step:
            for dep_id in step.depends_on:
                dependencies.add(dep_id)
                dependencies.update(self._get_step_dependencies_recursive(dep_id))
        
        return dependencies

    def get_execution_summary(self) -> Table:
        """Get a summary of the last execution.
        
        Returns:
            Rich table with execution summary
        """
        table = Table(title="Execution Summary")
        table.add_column("Step ID", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Output Keys")
        
        for step in self.dag.steps:
            if step.id in self.execution_results:
                output_keys = ", ".join(self.execution_results[step.id].keys())
                status = "✅ Completed"
            else:
                output_keys = "N/A"
                status = "⏸️ Not executed"
            
            table.add_row(step.id, step.type, status, output_keys)
        
        return table

    def clear_cache(self) -> None:
        """Clear the pipeline cache."""
        cleared_count = self.cache.clear()
        console.print(f"🗑️ Cleared {cleared_count} cache entries", style="yellow")

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        return self.cache.get_stats()

    def export_results(self, output_path: Path, format: str = "json") -> None:
        """Export execution results to file.
        
        Args:
            output_path: Path to write results
            format: Output format ('json' or 'yaml')
        """
        import json
        
        if format == "json":
            with open(output_path, "w") as f:
                json.dump(self.execution_results, f, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        console.print(f"📄 Results exported to {output_path}", style="green")

    def __repr__(self) -> str:
        """String representation of the runner."""
        return f"PipelineRunner(pipeline='{self.pipeline.pipeline.name}', steps={len(self.dag.steps)})"
