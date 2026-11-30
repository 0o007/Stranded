import asyncio
import concurrent.futures
import threading

import pytest

from stranded.a.execution import loop, schedule, thread_pool


async def get_ident() -> int:
    return threading.get_ident()


async def get_running_loop() -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_runs_nothing_until_called() -> None:
    called_list: list[int] = []

    async def record() -> int:
        called_list.append(1)
        return 1

    f = schedule.T(executor_t=loop.T(asyncio.get_running_loop()))(record)
    assert called_list == []
    assert await f() == 1
    assert called_list == [1]


@pytest.mark.asyncio
async def test_runs_f_through_a_loop_executor() -> None:
    f = schedule.T(executor_t=loop.T(asyncio.get_running_loop()))(get_running_loop)
    assert await f() is asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_runs_f_through_a_thread_pool_executor() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        f = schedule.T(executor_t=thread_pool.T(thread_pool_executor))(get_ident)
        assert await f() != threading.get_ident()


@pytest.mark.asyncio
async def test_runs_f_from_a_pool_thread_back_on_a_loop() -> None:
    f = schedule.T(executor_t=loop.T(asyncio.get_running_loop()))(get_running_loop)
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        assert await thread_pool.T(thread_pool_executor)(f) is asyncio.get_running_loop()
