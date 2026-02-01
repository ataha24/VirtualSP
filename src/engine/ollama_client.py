"""
Ollama Client

Async client for Ollama's API with an OpenAI-compatible interface.
Enables local LLM inference without external API keys.
"""

import os
import json
import httpx
from typing import Optional, List, Dict, Any


class OllamaClient:
    """
    OpenAI-compatible async client for Ollama.
    
    Wraps Ollama's REST API to provide a similar interface to OpenAI's SDK.
    This allows minimal code changes when switching between providers.
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        timeout: float = 120.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)
    
    async def chat_completions_create(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        format: Optional[str] = None,  # "json" for JSON mode
    ) -> Dict[str, Any]:
        """
        Create a chat completion using Ollama.
        
        Args:
            model: Model name (e.g., "llama3.2", "mistral", "phi3")
            messages: List of {"role": "user/assistant/system", "content": "..."}
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate (optional)
            format: Set to "json" for JSON output mode
            
        Returns:
            Response dict with structure similar to OpenAI's response
        """
        options = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        
        if format:
            payload["format"] = format
        
        try:
            response = await self._client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except httpx.ConnectError:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Is Ollama running? Start it with: ollama serve"
            )
        except httpx.TimeoutException:
            raise TimeoutError(
                f"Ollama request timed out after {self.timeout}s. "
                "Try a smaller model or increase timeout."
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ValueError(
                    f"Model '{model}' not found. "
                    f"Pull it with: ollama pull {model}"
                )
            raise
    
    async def check_health(self) -> bool:
        """Check if Ollama server is running and responsive."""
        try:
            response = await self._client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except:
            return False
    
    async def list_models(self) -> List[str]:
        """List available models on the Ollama server."""
        try:
            response = await self._client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
        except:
            return []
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, *args):
        await self.close()
