"""Tests for the DAG engine."""

import pytest
from unittest.mock import Mock

from pyflowkit.engine.dag import DAG, DAGValidationError
from pyflowkit.engine.step import Step, StepConfig


class MockStepConfig(StepConfig):
    """Mock step configuration for testing."""
    value: int = 1


class MockStep(Step[MockStepConfig]):
    """Mock step for testing."""
    
    def execute(self, inputs):
        return {"result": self.config.value * 2}


class TestDAG:
    """Test cases for DAG class."""
    
    def test_empty_dag(self):
        """Test creating an empty DAG."""
        dag = DAG([])
        assert len(dag) == 0
        assert dag.get_execution_order() == []
    
    def test_single_step_dag(self):
        """Test DAG with a single step."""
        step = MockStep("step1", MockStepConfig(value=5))
        dag = DAG([step])
        
        assert len(dag) == 1
        assert "step1" in dag
        assert dag.get_step("step1") == step
        
        execution_order = dag.get_execution_order()
        assert len(execution_order) == 1
        assert execution_order[0] == step
    
    def test_linear_dependency(self):
        """Test DAG with linear dependencies."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        step3 = MockStep("step3", MockStepConfig(value=3), depends_on=["step2"])
        
        dag = DAG([step1, step2, step3])
        
        execution_order = dag.get_execution_order()
        assert [s.id for s in execution_order] == ["step1", "step2", "step3"]
    
    def test_parallel_steps(self):
        """Test DAG with parallel steps."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2))
        step3 = MockStep("step3", MockStepConfig(value=3), depends_on=["step1", "step2"])
        
        dag = DAG([step1, step2, step3])
        
        execution_order = dag.get_execution_order()
        assert len(execution_order) == 3
        
        # step1 and step2 should come before step3
        step3_index = next(i for i, s in enumerate(execution_order) if s.id == "step3")
        step1_index = next(i for i, s in enumerate(execution_order) if s.id == "step1")
        step2_index = next(i for i, s in enumerate(execution_order) if s.id == "step2")
        
        assert step1_index < step3_index
        assert step2_index < step3_index
    
    def test_duplicate_step_ids(self):
        """Test that duplicate step IDs are detected."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step1", MockStepConfig(value=2))  # Duplicate ID
        
        with pytest.raises(DAGValidationError, match="Duplicate step IDs"):
            DAG([step1, step2])
    
    def test_missing_dependency(self):
        """Test that missing dependencies are detected."""
        step1 = MockStep("step1", MockStepConfig(value=1), depends_on=["nonexistent"])
        
        with pytest.raises(DAGValidationError, match="missing step"):
            DAG([step1])
    
    def test_cycle_detection(self):
        """Test that cycles are detected."""
        step1 = MockStep("step1", MockStepConfig(value=1), depends_on=["step2"])
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        
        with pytest.raises(DAGValidationError, match="cycles"):
            DAG([step1, step2])
    
    def test_get_dependencies(self):
        """Test getting step dependencies."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        
        dag = DAG([step1, step2])
        
        deps = dag.get_dependencies("step2")
        assert len(deps) == 1
        assert deps[0] == step1
        
        deps = dag.get_dependencies("step1")
        assert len(deps) == 0
    
    def test_get_dependents(self):
        """Test getting step dependents."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        
        dag = DAG([step1, step2])
        
        dependents = dag.get_dependents("step1")
        assert len(dependents) == 1
        assert dependents[0] == step2
        
        dependents = dag.get_dependents("step2")
        assert len(dependents) == 0
    
    def test_root_and_leaf_steps(self):
        """Test identifying root and leaf steps."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2))
        step3 = MockStep("step3", MockStepConfig(value=3), depends_on=["step1", "step2"])
        
        dag = DAG([step1, step2, step3])
        
        root_steps = dag.get_root_steps()
        assert len(root_steps) == 2
        assert set(s.id for s in root_steps) == {"step1", "step2"}
        
        leaf_steps = dag.get_leaf_steps()
        assert len(leaf_steps) == 1
        assert leaf_steps[0].id == "step3"
    
    def test_subgraph(self):
        """Test creating subgraphs."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        step3 = MockStep("step3", MockStepConfig(value=3), depends_on=["step2"])
        
        dag = DAG([step1, step2, step3])
        
        # Create subgraph with step1 and step2
        subgraph = dag.subgraph({"step1", "step2"})
        assert len(subgraph) == 2
        assert "step1" in subgraph
        assert "step2" in subgraph
        assert "step3" not in subgraph
        
        # Check that dependencies are preserved
        sub_step2 = subgraph.get_step("step2")
        assert sub_step2.depends_on == ["step1"]
    
    def test_to_dict(self):
        """Test converting DAG to dictionary."""
        step1 = MockStep("step1", MockStepConfig(value=1))
        step2 = MockStep("step2", MockStepConfig(value=2), depends_on=["step1"])
        
        dag = DAG([step1, step2])
        dag_dict = dag.to_dict()
        
        assert "steps" in dag_dict
        assert len(dag_dict["steps"]) == 2
        
        step_ids = [s["id"] for s in dag_dict["steps"]]
        assert "step1" in step_ids
        assert "step2" in step_ids
