"""
Concurrent task execution using ThreadPoolExecutor.

WHY MULTITHREADING HERE:
    Some operations benefit from concurrency — for example, fetching
    details of 10 media items can be parallelised because each fetch
    is an independent database read.  Similarly, generating
    recommendations for several users can run in parallel.

    Python's GIL doesn't block I/O-bound tasks (database reads, Redis
    calls), so threading is effective for our use case.

THREAD SAFETY:
    Each submitted task receives its own SQLAlchemy session via a wrapper
    function.  Sessions are NEVER shared across threads.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from app.config.settings import settings

logger = logging.getLogger(__name__)


class TaskExecutor:
    """
    Runs a list of callables concurrently and collects results.

    Usage:
        executor = TaskExecutor()
        results = executor.run_tasks([
            lambda: fetch_media(1),
            lambda: fetch_media(2),
            lambda: fetch_media(3),
        ])
    """

    def __init__(self, max_workers: int | None = None) -> None:
        self.max_workers = max_workers or settings.MAX_WORKERS

    def run_tasks(
        self, tasks: list[Callable[[], Any]]
    ) -> list[Any]:
        """
        Submit all tasks to the thread pool, wait for completion,
        and return results in the order they finish.

        Tasks that raise exceptions are logged and their result is None.
        """
        results: list[Any] = []
        if not tasks:
            return results

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            future_to_index = {
                pool.submit(task): idx for idx, task in enumerate(tasks)
            }
            ordered: dict[int, Any] = {}
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                try:
                    ordered[idx] = future.result()
                except Exception as exc:
                    logger.error("Task %d raised an error: %s", idx, exc)
                    ordered[idx] = None

        # Return in original submission order
        results = [ordered[i] for i in range(len(tasks))]
        logger.debug("Executed %d tasks concurrently", len(tasks))
        return results

    def run_tasks_for_items(
        self,
        items: list[Any],
        func: Callable[[Any], Any],
    ) -> list[Any]:
        """
        Convenience wrapper: apply `func` to each item in `items`
        concurrently.
        """
        tasks = [lambda item=item: func(item) for item in items]
        return self.run_tasks(tasks)