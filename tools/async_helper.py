"""
Thread-safe execution helper to run async coroutines from synchronous CrewAI tools,
even when invoked from inside an existing async event loop (e.g. FastAPI / pytest-asyncio).
"""
import asyncio
import concurrent.futures
from typing import Any, Coroutine


def run_coro_sync(coro: Coroutine) -> Any:
    """Safely runs a coroutine synchronously without event loop collisions."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(asyncio.run, coro)
            return future.result()
    else:
        return asyncio.run(coro)
