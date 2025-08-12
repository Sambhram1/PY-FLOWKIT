"""CSV data processing step implementation."""

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import Field

from pyflowkit.engine.step import Step, StepConfig


class CSVStepConfig(StepConfig):
    """Configuration for CSV processing step."""
    
    # Input options
    file: Optional[str] = Field(None, description="Input CSV file path")
    columns: Optional[List[str]] = Field(None, description="Columns to read (all if None)")
    delimiter: str = Field(",", description="CSV delimiter")
    encoding: str = Field("utf-8", description="File encoding")
    skip_rows: int = Field(0, description="Number of rows to skip at start")
    max_rows: Optional[int] = Field(None, description="Maximum number of rows to read")
    
    # Output options
    output_file: Optional[str] = Field(None, description="Output CSV file path")
    output_columns: Optional[List[str]] = Field(None, description="Columns to output")
    
    # Processing options
    filter_empty: bool = Field(True, description="Filter out empty rows")
    strip_whitespace: bool = Field(True, description="Strip whitespace from values")


class CSVStep(Step[CSVStepConfig]):
    """Step for reading and writing CSV files.
    
    This step can:
    - Read CSV files with configurable options
    - Filter and transform data
    - Write results to new CSV files
    - Handle various CSV formats and encodings
    
    Example configuration:
    ```toml
    [[steps]]
    id = "load_data"
    type = "csv"
    config = { 
        file = "data/input.csv", 
        columns = ["name", "email", "text"],
        output_file = "data/processed.csv"
    }
    ```
    """

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute CSV processing step.
        
        Args:
            inputs: Inputs from upstream steps
            
        Returns:
            Dictionary containing:
            - data: List of dictionaries with CSV data
            - row_count: Number of rows processed
            - columns: List of column names
            - file_path: Path to output file (if saved)
        """
        data = []
        
        # Read from input file if specified
        if self.config.file:
            data = self._read_csv_file()
        
        # Process data from upstream steps
        if inputs:
            upstream_data = self._collect_upstream_data(inputs)
            data.extend(upstream_data)
        
        if not data:
            return {
                "data": [],
                "row_count": 0,
                "columns": [],
                "message": "No data to process"
            }
        
        # Apply filtering and transformations
        processed_data = self._process_data(data)
        
        # Determine output columns
        output_columns = self.config.output_columns or list(processed_data[0].keys())
        
        # Write to output file if specified
        output_path = None
        if self.config.output_file:
            output_path = self._write_csv_file(processed_data, output_columns)
        
        return {
            "data": processed_data,
            "row_count": len(processed_data),
            "columns": output_columns,
            "file_path": str(output_path) if output_path else None,
        }

    def _read_csv_file(self) -> List[Dict[str, Any]]:
        """Read data from CSV file."""
        file_path = Path(self.config.file)
        
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        data = []
        
        with open(file_path, 'r', encoding=self.config.encoding) as csvfile:
            # Skip initial rows if specified
            for _ in range(self.config.skip_rows):
                next(csvfile, None)
            
            reader = csv.DictReader(csvfile, delimiter=self.config.delimiter)
            
            # Filter columns if specified
            if self.config.columns:
                fieldnames = [col for col in reader.fieldnames or [] 
                             if col in self.config.columns]
            else:
                fieldnames = reader.fieldnames or []
            
            row_count = 0
            for row in reader:
                # Apply max rows limit
                if self.config.max_rows and row_count >= self.config.max_rows:
                    break
                
                # Filter to specified columns
                filtered_row = {col: row.get(col, '') for col in fieldnames}
                
                # Apply transformations
                if self.config.strip_whitespace:
                    filtered_row = {k: str(v).strip() for k, v in filtered_row.items()}
                
                # Filter empty rows
                if self.config.filter_empty and not any(filtered_row.values()):
                    continue
                
                data.append(filtered_row)
                row_count += 1
        
        return data

    def _collect_upstream_data(self, inputs: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Collect and merge data from upstream steps."""
        upstream_data = []
        
        for step_id, step_output in inputs.items():
            if isinstance(step_output, dict) and 'data' in step_output:
                step_data = step_output['data']
                if isinstance(step_data, list):
                    upstream_data.extend(step_data)
        
        return upstream_data

    def _process_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply processing transformations to data."""
        processed = []
        
        for row in data:
            # Apply any additional processing here
            # This is where you could add custom transformations
            processed_row = dict(row)
            processed.append(processed_row)
        
        return processed

    def _write_csv_file(self, data: List[Dict[str, Any]], columns: List[str]) -> Path:
        """Write data to CSV file."""
        output_path = Path(self.config.output_file)
        
        # Create directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', newline='', encoding=self.config.encoding) as csvfile:
            writer = csv.DictWriter(
                csvfile, 
                fieldnames=columns,
                delimiter=self.config.delimiter
            )
            
            writer.writeheader()
            for row in data:
                # Filter row to only include specified columns
                filtered_row = {col: row.get(col, '') for col in columns}
                writer.writerow(filtered_row)
        
        return output_path
