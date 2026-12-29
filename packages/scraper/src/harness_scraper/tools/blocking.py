"""可超时的阻塞调用：使用 daemon 线程，避免挂起的同步请求阻塞进程退出。"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from contextlib import suppress
from typing import TypeVar

T = TypeVar("T")


async def run_blocking_daemon(func: Callable[..., T], *args, timeout: float) -> T:
    loop = asyncio.get_running_loop()
    future: asyncio.Future[T] = loop.create_future()

    def resolve_result(result: T) -> None:
        if not future.done():
            future.set_result(result)

    def resolve_error(exc: BaseException) -> None:
        if not future.done():
            future.set_exception(exc)

    def runner() -> None:
        try:
            result = func(*args)
        except BaseException as exc:
            with suppress(RuntimeError):
                loop.call_soon_threadsafe(resolve_error, exc)
        else:
            with suppress(RuntimeError):
                loop.call_soon_threadsafe(resolve_result, result)

    threading.Thread(target=runner, daemon=True, name="blocking-daemon").start()
    try:
        return await asyncio.wait_for(future, timeout=timeout)
    except (TimeoutError, asyncio.exceptions.TimeoutError) as exc:
        raise TimeoutError(f"blocking_call_timeout:{timeout}s") from exc
