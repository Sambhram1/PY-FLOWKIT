"""API fetch step implementation."""

import json
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from pydantic import Field

from pyflowkit.engine.step import Step, StepConfig


class APIFetchStepConfig(StepConfig):
    """Configuration for API fetch step."""
    
    url: str = Field(..., description="API endpoint URL")
    method: str = Field("GET", description="HTTP method")
    headers: Optional[Dict[str, str]] = Field(None, description="Request headers")
    params: Optional[Dict[str, Any]] = Field(None, description="Query parameters")
    data: Optional[Dict[str, Any]] = Field(None, description="Request body data")
    json_data: Optional[Dict[str, Any]] = Field(None, description="JSON request body")
    timeout: int = Field(30, description="Request timeout in seconds")
    retries: int = Field(3, description="Number of retry attempts")
    retry_delay: float = Field(1.0, description="Delay between retries in seconds")
    
    # Response processing
    response_format: str = Field("json", description="Expected response format (json, text, binary)")
    extract_path: Optional[str] = Field(None, description="JSON path to extract from response")
    
    # Authentication
    auth_type: Optional[str] = Field(None, description="Authentication type (bearer, basic)")
    auth_token: Optional[str] = Field(None, description="Authentication token")
    auth_username: Optional[str] = Field(None, description="Username for basic auth")
    auth_password: Optional[str] = Field(None, description="Password for basic auth")


class APIFetchStep(Step[APIFetchStepConfig]):
    """Step for making HTTP API requests.
    
    This step can:
    - Make HTTP requests with various methods
    - Handle authentication (Bearer token, Basic auth)
    - Process different response formats
    - Implement retry logic with exponential backoff
    - Extract specific data from JSON responses
    
    Example configuration:
    ```toml
    [[steps]]
    id = "fetch_data"
    type = "api_fetch"
    config = {
        url = "https://api.example.com/data",
        method = "GET",
        headers = { "Accept" = "application/json" },
        auth_type = "bearer",
        auth_token = "${API_TOKEN}",
        extract_path = "data.items"
    }
    ```
    """

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute API fetch step.
        
        Args:
            inputs: Inputs from upstream steps
            
        Returns:
            Dictionary containing:
            - data: Response data
            - status_code: HTTP status code
            - headers: Response headers
            - url: Final URL that was requested
            - duration: Request duration in seconds
        """
        # Prepare request parameters
        url = self._prepare_url(inputs)
        headers = self._prepare_headers(inputs)
        params = self._prepare_params(inputs)
        data = self._prepare_data(inputs)
        
        # Make request with retries
        start_time = time.time()
        response = self._make_request_with_retries(url, headers, params, data)
        duration = time.time() - start_time
        
        # Process response
        processed_data = self._process_response(response)
        
        return {
            "data": processed_data,
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "url": response.url,
            "duration": duration,
        }

    def _prepare_url(self, inputs: Dict[str, Any]) -> str:
        """Prepare the request URL with templating support."""
        url = self.config.url
        
        # Simple template substitution from inputs
        for step_id, step_output in inputs.items():
            if isinstance(step_output, dict):
                for key, value in step_output.items():
                    placeholder = f"{{{step_id}.{key}}}"
                    url = url.replace(placeholder, str(value))
        
        return url

    def _prepare_headers(self, inputs: Dict[str, Any]) -> Dict[str, str]:
        """Prepare request headers including authentication."""
        headers = dict(self.config.headers or {})
        
        # Add authentication headers
        if self.config.auth_type == "bearer" and self.config.auth_token:
            headers["Authorization"] = f"Bearer {self.config.auth_token}"
        
        # Add default headers
        if "User-Agent" not in headers:
            headers["User-Agent"] = "PyFlowKit/1.0"
        
        return headers

    def _prepare_params(self, inputs: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Prepare query parameters."""
        params = dict(self.config.params or {})
        
        # Template substitution for params
        for key, value in params.items():
            if isinstance(value, str):
                for step_id, step_output in inputs.items():
                    if isinstance(step_output, dict):
                        for output_key, output_value in step_output.items():
                            placeholder = f"{{{step_id}.{output_key}}}"
                            value = value.replace(placeholder, str(output_value))
                params[key] = value
        
        return params if params else None

    def _prepare_data(self, inputs: Dict[str, Any]) -> Optional[Any]:
        """Prepare request body data."""
        if self.config.json_data:
            return json.dumps(self.config.json_data)
        
        if self.config.data:
            return self.config.data
        
        return None

    def _make_request_with_retries(
        self, 
        url: str, 
        headers: Dict[str, str], 
        params: Optional[Dict[str, Any]], 
        data: Optional[Any]
    ) -> requests.Response:
        """Make HTTP request with retry logic."""
        session = requests.Session()
        
        # Set up authentication
        if self.config.auth_type == "basic":
            session.auth = (self.config.auth_username, self.config.auth_password)
        
        last_exception = None
        
        for attempt in range(self.config.retries + 1):
            try:
                response = session.request(
                    method=self.config.method,
                    url=url,
                    headers=headers,
                    params=params,
                    data=data if self.config.method in ['POST', 'PUT', 'PATCH'] else None,
                    timeout=self.config.timeout,
                )
                
                # Check for HTTP errors
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                last_exception = e
                
                if attempt < self.config.retries:
                    # Exponential backoff
                    delay = self.config.retry_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                else:
                    break
        
        # All retries failed
        raise Exception(f"API request failed after {self.config.retries + 1} attempts: {last_exception}")

    def _process_response(self, response: requests.Response) -> Any:
        """Process the HTTP response based on configured format."""
        if self.config.response_format == "json":
            try:
                data = response.json()
                
                # Extract specific path from JSON response
                if self.config.extract_path:
                    data = self._extract_json_path(data, self.config.extract_path)
                
                return data
                
            except json.JSONDecodeError as e:
                raise Exception(f"Failed to parse JSON response: {e}")
        
        elif self.config.response_format == "text":
            return response.text
        
        elif self.config.response_format == "binary":
            return response.content
        
        else:
            raise ValueError(f"Unsupported response format: {self.config.response_format}")

    def _extract_json_path(self, data: Any, path: str) -> Any:
        """Extract data from JSON using dot notation path."""
        current = data
        
        for key in path.split('.'):
            if isinstance(current, dict):
                current = current.get(key)
            elif isinstance(current, list) and key.isdigit():
                index = int(key)
                current = current[index] if 0 <= index < len(current) else None
            else:
                return None
            
            if current is None:
                return None
        
        return current
