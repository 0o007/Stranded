import asyncio

import pytest

from stranded.a.execution import loop, schedule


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
