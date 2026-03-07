"""
Hugging Face Inference Providers Client

Async client for Hugging Face Inference Providers API with an OpenAI-compatible interface.
Queries models hosted through Hugging Face's provider network.
"""

import os
import json
import httpx
from typing import Optional, List, Dict, Any


class HuggingFaceClient:
    """
    OpenAI-compatible async client for Hugging Face Inference Providers.
    
    Uses Hugging Face's router API to access models from various providers.
    Requires HF_API_KEY environment variable.
    """
    
    def __init__(
        self,
        model_name: str = "meta-llama/Llama-3.1-8B-Instruct:fastest",
        api_key: Optional[str] = None,
        timeout: float = 120.0,
    ):
        self.model_name = model_name
        self.api_key = api_key or os.getenv("HF_API_KEY")
        self.timeout = timeout
        self.base_url = "https://router.huggingface.co/v1"
        self._client = httpx.AsyncClient(timeout=timeout)
        
        if not self.api_key:
            raise ValueError(
                "HF_API_KEY environment variable not set. "
                "Get your key from https://huggingface.co/settings/tokens"
            )
    
    async def chat_completions_create(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        format: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a chat completion using Hugging Face Inference Providers.
        
        Args:
            model: Model name (ignored, uses self.model_name)
            messages: List of {"role": "user/assistant/system", "content": "..."}
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            format: "json" mode (not fully supported)
            
        Returns:
            Response dict with structure similar to Ollama's response
        """
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 512,
            "stream": False,
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        try:
            response = await self._client.post(
                url,
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            result = response.json()
            
            # Return in Ollama format for consistency
            return {
                "message": {
                    "role": "assistant",
                    "content": result["choices"][0]["message"]["content"].strip(),
                },
                "done": True,
            }
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise ValueError("Invalid HF_API_KEY. Check your token at https://huggingface.co/settings/tokens")
            elif e.response.status_code == 429:
                raise TimeoutError("Rate limit exceeded. Try again later or upgrade your plan.")
            elif e.response.status_code == 503:
                raise TimeoutError(
                    f"Model '{self.model_name}' is not available or loading. "
                    "Try a different model or provider suffix (e.g., :fastest, :cheapest)"
                )
            raise
        except httpx.ConnectError:
            raise ConnectionError(
                "Cannot connect to Hugging Face API. Check your internet connection."
            )
        except httpx.TimeoutException:
            raise TimeoutError(
                f"Hugging Face request timed out after {self.timeout}s. "
                "Try a smaller timeout or a different model."
            )
    
    async def check_health(self) -> bool:
        """Check if the API is accessible."""
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            response = await self._client.get(
                f"{self.base_url}/models",
                headers=headers,
                timeout=10.0,
            )
            return response.status_code == 200
        except:
            return False
    
    async def list_models(self) -> List[str]:
        """List available models."""
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            response = await self._client.get(
                f"{self.base_url}/models",
                headers=headers,
            )
            response.raise_for_status()
            result = response.json()
            return [model["id"] for model in result.get("data", [])]
        except:
            return []
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, *args):
        await self.close()