"""OpenAI API integration step implementation."""

from typing import Any, Dict, List, Optional, Union

from pydantic import Field

from pyflowkit.engine.step import Step, StepConfig


class OpenAIPromptStepConfig(StepConfig):
    """Configuration for OpenAI prompt step."""
    
    # Model configuration
    model: str = Field("gpt-3.5-turbo", description="OpenAI model to use")
    api_key: Optional[str] = Field(None, description="OpenAI API key (use environment variable if None)")
    api_base: Optional[str] = Field(None, description="Custom API base URL")
    
    # Prompt configuration
    prompt: Optional[str] = Field(None, description="Static prompt text")
    prompt_template: Optional[str] = Field(None, description="Prompt template with placeholders")
    system_message: Optional[str] = Field(None, description="System message for chat models")
    
    # Generation parameters
    temperature: float = Field(0.7, description="Sampling temperature")
    max_tokens: Optional[int] = Field(None, description="Maximum tokens to generate")
    top_p: float = Field(1.0, description="Top-p sampling parameter")
    frequency_penalty: float = Field(0.0, description="Frequency penalty")
    presence_penalty: float = Field(0.0, description="Presence penalty")
    stop: Optional[Union[str, List[str]]] = Field(None, description="Stop sequences")
    
    # Input/output configuration
    input_column: Optional[str] = Field(None, description="Column name to use as input")
    output_column: str = Field("openai_response", description="Column name for output")
    
    # Batch processing
    batch_size: int = Field(1, description="Number of requests to process in parallel")
    rate_limit_delay: float = Field(0.1, description="Delay between requests in seconds")
    
    # Response processing
    extract_content: bool = Field(True, description="Extract only content from response")
    include_metadata: bool = Field(False, description="Include usage and model metadata")


class OpenAIPromptStep(Step[OpenAIPromptStepConfig]):
    """Step for making OpenAI API calls.
    
    This step can:
    - Generate text using OpenAI models (GPT-3.5, GPT-4, etc.)
    - Process batch requests with rate limiting
    - Handle both completion and chat models
    - Apply prompt templates with variable substitution
    - Extract embeddings (for embedding models)
    
    Example configuration:
    ```toml
    [[steps]]
    id = "generate_summaries"
    type = "openai_prompt"
    config = {
        model = "gpt-3.5-turbo",
        prompt_template = "Summarize this text: {text}",
        input_column = "text",
        output_column = "summary",
        temperature = 0.3,
        max_tokens = 150
    }
    ```
    
    Note: This is a skeleton implementation. In a real implementation,
    you would need to install the OpenAI library and handle authentication.
    """

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute OpenAI prompt step.
        
        Args:
            inputs: Inputs from upstream steps
            
        Returns:
            Dictionary containing:
            - data: List of dictionaries with original data plus OpenAI responses
            - request_count: Number of API requests made
            - total_tokens: Total tokens used (if available)
            - cost_estimate: Estimated cost in USD (if available)
        """
        # Collect input data
        data = self._collect_input_data(inputs)
        
        if not data:
            return {
                "data": [],
                "request_count": 0,
                "total_tokens": 0,
                "message": "No data to process"
            }
        
        # Process data through OpenAI API
        processed_data = []
        total_tokens = 0
        request_count = 0
        
        for item in data:
            try:
                # Generate prompt for this item
                prompt = self._generate_prompt(item)
                
                # Make API call (skeleton implementation)
                response = self._call_openai_api(prompt)
                
                # Process response
                processed_item = dict(item)
                if self.config.extract_content:
                    processed_item[self.config.output_column] = response.get("content", "")
                else:
                    processed_item[self.config.output_column] = response
                
                # Add metadata if requested
                if self.config.include_metadata:
                    processed_item[f"{self.config.output_column}_metadata"] = {
                        "model": self.config.model,
                        "tokens": response.get("usage", {}).get("total_tokens", 0),
                        "prompt_tokens": response.get("usage", {}).get("prompt_tokens", 0),
                        "completion_tokens": response.get("usage", {}).get("completion_tokens", 0),
                    }
                
                processed_data.append(processed_item)
                total_tokens += response.get("usage", {}).get("total_tokens", 0)
                request_count += 1
                
                # Rate limiting
                if self.config.rate_limit_delay > 0:
                    import time
                    time.sleep(self.config.rate_limit_delay)
                
            except Exception as e:
                # Handle API errors gracefully
                processed_item = dict(item)
                processed_item[self.config.output_column] = f"Error: {str(e)}"
                processed_data.append(processed_item)
        
        return {
            "data": processed_data,
            "request_count": request_count,
            "total_tokens": total_tokens,
            "cost_estimate": self._estimate_cost(total_tokens),
        }

    def _collect_input_data(self, inputs: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Collect input data from upstream steps."""
        data = []
        
        for step_id, step_output in inputs.items():
            if isinstance(step_output, dict) and 'data' in step_output:
                step_data = step_output['data']
                if isinstance(step_data, list):
                    data.extend(step_data)
        
        return data

    def _generate_prompt(self, item: Dict[str, Any]) -> str:
        """Generate prompt for a single data item."""
        if self.config.prompt:
            return self.config.prompt
        
        if self.config.prompt_template:
            # Simple template substitution
            prompt = self.config.prompt_template
            for key, value in item.items():
                placeholder = f"{{{key}}}"
                prompt = prompt.replace(placeholder, str(value))
            return prompt
        
        if self.config.input_column and self.config.input_column in item:
            return str(item[self.config.input_column])
        
        # Fallback: use the first string value found
        for value in item.values():
            if isinstance(value, str) and value.strip():
                return value
        
        raise ValueError("No suitable input found for prompt generation")

    def _call_openai_api(self, prompt: str) -> Dict[str, Any]:
        """Make OpenAI API call (skeleton implementation).
        
        In a real implementation, this would:
        1. Import the OpenAI library
        2. Initialize the client with API key
        3. Make the appropriate API call based on model type
        4. Handle errors and retries
        5. Return the structured response
        """
        # Skeleton implementation - returns mock data
        return {
            "content": f"[Mock OpenAI response for: {prompt[:50]}...]",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30,
            },
            "model": self.config.model,
            "finish_reason": "stop",
        }
        
        # Real implementation would look like:
        # try:
        #     import openai
        #     
        #     client = openai.OpenAI(
        #         api_key=self.config.api_key or os.getenv("OPENAI_API_KEY"),
        #         base_url=self.config.api_base,
        #     )
        #     
        #     if self._is_chat_model():
        #         messages = []
        #         if self.config.system_message:
        #             messages.append({"role": "system", "content": self.config.system_message})
        #         messages.append({"role": "user", "content": prompt})
        #         
        #         response = client.chat.completions.create(
        #             model=self.config.model,
        #             messages=messages,
        #             temperature=self.config.temperature,
        #             max_tokens=self.config.max_tokens,
        #             top_p=self.config.top_p,
        #             frequency_penalty=self.config.frequency_penalty,
        #             presence_penalty=self.config.presence_penalty,
        #             stop=self.config.stop,
        #         )
        #         
        #         return {
        #             "content": response.choices[0].message.content,
        #             "usage": response.usage.model_dump(),
        #             "model": response.model,
        #             "finish_reason": response.choices[0].finish_reason,
        #         }
        #     else:
        #         # Handle completion models
        #         response = client.completions.create(
        #             model=self.config.model,
        #             prompt=prompt,
        #             temperature=self.config.temperature,
        #             max_tokens=self.config.max_tokens,
        #             top_p=self.config.top_p,
        #             frequency_penalty=self.config.frequency_penalty,
        #             presence_penalty=self.config.presence_penalty,
        #             stop=self.config.stop,
        #         )
        #         
        #         return {
        #             "content": response.choices[0].text,
        #             "usage": response.usage.model_dump(),
        #             "model": response.model,
        #             "finish_reason": response.choices[0].finish_reason,
        #         }
        # 
        # except Exception as e:
        #     raise Exception(f"OpenAI API call failed: {e}")

    def _is_chat_model(self) -> bool:
        """Check if the model is a chat model."""
        chat_models = ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"]
        return any(chat_model in self.config.model for chat_model in chat_models)

    def _estimate_cost(self, total_tokens: int) -> float:
        """Estimate cost based on token usage and model."""
        # Simplified cost estimation - real implementation would use current pricing
        model_costs = {
            "gpt-3.5-turbo": 0.0015 / 1000,  # $0.0015 per 1K tokens
            "gpt-4": 0.03 / 1000,            # $0.03 per 1K tokens
            "text-embedding-ada-002": 0.0001 / 1000,  # $0.0001 per 1K tokens
        }
        
        cost_per_token = model_costs.get(self.config.model, 0.002 / 1000)
        return total_tokens * cost_per_token
