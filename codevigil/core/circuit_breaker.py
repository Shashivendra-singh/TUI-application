import asyncio
import logging
from functools import wraps
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class CircuitBreakerError(Exception):
    def __init__(self, exit_code: int, reason: str):
        self.exit_code = exit_code
        self.reason = reason
        super().__init__(f"Circuit Breaker Triggered: {reason} (Code: {exit_code})")

class LLMCircuitBreaker:
    """Context manager for adding circuit breaking to LLM calls."""
    def __init__(self):
        self.max_retries = 3
        self.backoff_factors = [2, 4, 8]
        # Treat typical provider exceptions wrapped by models/LangChain
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # Not natively handling here since it's easier to handle inside the decorator loop
            pass
            
    async def call(self, coro_func, *args, **kwargs):
        for attempt in range(self.max_retries + 1):
            try:
                result = await coro_func(*args, **kwargs)
                return result
            except Exception as e:
                error_str = str(e).lower()
                status_code = getattr(e, 'status_code', None)
                if status_code is None:
                    # heuristic parsing for litellm / custom Exceptions
                    if "429" in error_str: status_code = 429
                    elif "500" in error_str: status_code = 500
                    elif "502" in error_str: status_code = 502
                    elif "503" in error_str: status_code = 503
                    elif "504" in error_str: status_code = 504
                    elif "400" in error_str: status_code = 400
                    elif "401" in error_str: status_code = 401
                    elif "403" in error_str: status_code = 403
                
                # Do NOT retry on auth errors
                if status_code in [400, 401, 403]:
                    raise
                    
                # Retry on 429, 5xx
                if status_code in [429, 500, 502, 503, 504] or (status_code is None and attempt < self.max_retries):
                    if attempt == self.max_retries:
                        if status_code == 429:
                            raise CircuitBreakerError(exit_code=2, reason="rate_limit")
                        else:
                            raise CircuitBreakerError(exit_code=3, reason="provider_error")
                    else:
                        delay = self.backoff_factors[attempt]
                        status_label = f"HTTP {status_code}" if status_code else "Connection Refused/None"
                        logger.warning(f"LLM API Error ({status_label}). Retrying in {delay}s...")
                        await asyncio.sleep(delay)
                else:
                    raise

def with_circuit_breaker(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        breaker = LLMCircuitBreaker()
        async with breaker:
            return await breaker.call(func, *args, **kwargs)
    return wrapper
