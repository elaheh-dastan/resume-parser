"""
OpenAI-like SDK client with exponential backoff and logging.
"""
import asyncio
import logging
import time
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin

import httpx

logger = logging.getLogger(__name__)


class OpenAIClient:
    """
    OpenAI-like SDK client that supports custom endpoints with exponential backoff
    and token/elapsed time logging.
    
    Args:
        api_key: API key for authentication
        model: Model name to use
        base_url: Base URL for the API endpoint
        max_retries: Maximum number of retry attempts (default: 5)
        initial_backoff: Initial backoff delay in seconds (default: 1.0)
        max_backoff: Maximum backoff delay in seconds (default: 60.0)
        backoff_multiplier: Multiplier for exponential backoff (default: 2.0)
    """
    
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        max_retries: int = 5,
        initial_backoff: float = 1.0,
        max_backoff: float = 60.0,
        backoff_multiplier: float = 2.0,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.initial_backoff = initial_backoff
        self.max_backoff = max_backoff
        self.backoff_multiplier = backoff_multiplier
        
        # Setup HTTP client with authentication
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=60.0,
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff delay."""
        backoff = self.initial_backoff * (self.backoff_multiplier ** attempt)
        return min(backoff, self.max_backoff)
    
    async def _request_with_retry(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
    ) -> httpx.Response:
        """
        Make HTTP request with exponential backoff on 429 errors.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            json_data: Optional JSON payload
            
        Returns:
            httpx.Response object
            
        Raises:
            httpx.HTTPStatusError: If request fails after all retries
        """
        url = urljoin(self.base_url + "/", endpoint.lstrip("/"))
        start_time = time.time()
        
        for attempt in range(self.max_retries + 1):
            try:
                response = await self.client.request(
                    method=method,
                    url=url,
                    json=json_data,
                )
                
                elapsed_ms = (time.time() - start_time) * 1000
                
                # Handle rate limiting (429)
                if response.status_code == 429:
                    if attempt < self.max_retries:
                        backoff_delay = self._calculate_backoff(attempt)
                        logger.warning(
                            f"Rate limit hit (429). Retrying in {backoff_delay:.2f}s "
                            f"(attempt {attempt + 1}/{self.max_retries + 1})"
                        )
                        await asyncio.sleep(backoff_delay)
                        continue
                    else:
                        logger.error(
                            f"Rate limit error after {self.max_retries + 1} attempts. "
                            f"Elapsed: {elapsed_ms:.2f}ms"
                        )
                        response.raise_for_status()
                
                # Log successful request
                if response.status_code < 400:
                    # Try to extract token usage from response
                    token_info = self._extract_token_info(response)
                    logger.info(
                        f"Request successful. Elapsed: {elapsed_ms:.2f}ms, "
                        f"Status: {response.status_code}, {token_info}"
                    )
                
                response.raise_for_status()
                return response
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < self.max_retries:
                    backoff_delay = self._calculate_backoff(attempt)
                    elapsed_ms = (time.time() - start_time) * 1000
                    logger.warning(
                        f"Rate limit hit (429). Retrying in {backoff_delay:.2f}s "
                        f"(attempt {attempt + 1}/{self.max_retries + 1}). "
                        f"Elapsed so far: {elapsed_ms:.2f}ms"
                    )
                    await asyncio.sleep(backoff_delay)
                    continue
                else:
                    elapsed_ms = (time.time() - start_time) * 1000
                    logger.error(
                        f"Request failed after {attempt + 1} attempts. "
                        f"Status: {e.response.status_code}, Elapsed: {elapsed_ms:.2f}ms"
                    )
                    raise
            except Exception as e:
                elapsed_ms = (time.time() - start_time) * 1000
                logger.error(
                    f"Request error after {attempt + 1} attempts. "
                    f"Error: {str(e)}, Elapsed: {elapsed_ms:.2f}ms"
                )
                if attempt >= self.max_retries:
                    raise
        
        # Should not reach here, but just in case
        raise httpx.HTTPStatusError(
            "Max retries exceeded",
            request=httpx.Request(method, url),
            response=httpx.Response(429),
        )
    
    def _extract_token_info(self, response: httpx.Response) -> str:
        """Extract token usage information from response."""
        try:
            data = response.json()
            usage = data.get("usage", {})
            
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
            
            if total_tokens > 0:
                return (
                    f"Tokens - prompt: {prompt_tokens}, "
                    f"completion: {completion_tokens}, "
                    f"total: {total_tokens}"
                )
        except Exception:
            pass
        
        return "Tokens: N/A"
    
    async def chat_completions(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Create a chat completion (OpenAI-compatible endpoint).
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            temperature: Sampling temperature (optional)
            max_tokens: Maximum tokens to generate (optional)
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Response dictionary containing the completion and usage information
        """
        payload = {
            "model": self.model,
            "messages": messages,
        }
        
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        
        # Add any additional kwargs
        payload.update(kwargs)
        
        response = await self._request_with_retry(
            method="POST",
            endpoint="/v1/chat/completions",
            json_data=payload,
        )
        
        return response.json()
    
    async def completions(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Create a completion (OpenAI-compatible endpoint).
        
        Args:
            prompt: Text prompt to complete
            temperature: Sampling temperature (optional)
            max_tokens: Maximum tokens to generate (optional)
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Response dictionary containing the completion and usage information
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
        }
        
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        
        # Add any additional kwargs
        payload.update(kwargs)
        
        response = await self._request_with_retry(
            method="POST",
            endpoint="/v1/completions",
            json_data=payload,
        )
        
        return response.json()

