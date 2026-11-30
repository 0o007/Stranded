import asyncio
import concurrent.futures
import threading

import pytest

from stranded.a.execution import thread_pool


async def get_ident() -> int:
    return threading.get_ident()


async def get_running_loop() -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


async def fail() -> int:
    raise ValueError


@pytest.mark.asyncio
async def test_runs_f_on_a_pool_thread() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        assert await thread_pool.T(thread_pool_executor)(get_ident) != threading.get_ident()


@pytest.mark.asyncio
async def test_runs_f_in_another_event_loop() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        assert await thread_pool.T(thread_pool_executor)(get_running_loop) is not asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_raises_what_f_raises() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        with pytest.raises(ValueError):
            await thread_pool.T(thread_pool_executor)(fail)


@pytest.mark.asyncio
async def test_does_not_block_the_calling_event_loop() -> None:
    barrier = threading.Barrier(2)

    async def wait() -> int:
        return barrier.wait(timeout=5)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as thread_pool_executor:
        thread_pool_t = thread_pool.T(thread_pool_executor)
        assert sorted(await asyncio.gather(thread_pool_t(wait), thread_pool_t(wait))) == [0, 1]
