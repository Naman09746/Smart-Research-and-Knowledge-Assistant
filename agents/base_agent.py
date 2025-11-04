import asyncio
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class BaseAgent:
    """
    BaseAgent provides standardized behavior and lifecycle management
    for all AI agents in the system.
    """

    def __init__(self, name: str, model_name: Optional[str] = None):
        self.name = name
        self.model_name = model_name or "N/A"
        self._initialized = False
        self._last_health_check = None

    async def initialize(self):
        """
        Optional initialization (e.g. model loading or pipeline setup).
        """
        self._initialized = True
        self._last_health_check = time.time()
        logger.info(f"[{self.name}] initialized successfully.")

    async def execute(self, *args, **kwargs) -> Dict[str, Any]:
        """
        Must be implemented by subclasses.
        Handles timing, error wrapping, and structured responses.
        """
        raise NotImplementedError("Subclasses must implement execute().")

    async def _safe_execute(self, func, *args, **kwargs) -> Dict[str, Any]:
        """
        Internal wrapper with time profiling and graceful error handling.
        """
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            duration = time.time() - start_time
            return {
                "agent": self.name,
                "status": "success",
                "duration": round(duration, 3),
                "result": result,
            }
        except Exception as e:
            duration = time.time() - start_time
            logger.exception(f"[{self.name}] execution failed: {e}")
            return {
                "agent": self.name,
                "status": "failed",
                "error": str(e),
                "duration": round(duration, 3),
            }

    async def health_check(self) -> Dict[str, Any]:
        """
        Checks if the agent is initialized and responsive.
        Can be extended with GPU/CPU or model-specific tests.
        """
        alive = self._initialized
        now = time.time()
        delta = round(now - self._last_health_check, 2) if self._last_health_check else None
        self._last_health_check = now
        return {
            "agent": self.name,
            "model": self.model_name,
            "alive": alive,
            "last_check_delta": delta,
        }
