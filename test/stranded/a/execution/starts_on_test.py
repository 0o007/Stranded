import asyncio
import collections
import threading
import typing

import pytest

from stranded.a import state
from stranded.a.execution import connector, just, scheduler, sender, starts_on, then, upon_error


@pytest.fixture()
def abstract_event_loop() -> collections.abc.Iterator[asyncio.AbstractEventLoop]:
    abstract_event_loop = asyncio.new_event_loop()
    thread = threading.Thread(target=abstract_event_loop.run_forever)
    thread.start()
    try:
        yield abstract_event_loop
    finally:
        abstract_event_loop.call_soon_threadsafe(abstract_event_loop.stop)
        thread.join()
        abstract_event_loop.close()


async def to_str(i: int) -> str:
    return f'<{i}>'


async def get_running_loop() -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


async def fail() -> asyncio.AbstractEventLoop:
    raise ValueError


async def recover(exception: Exception) -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_the_senders_f_runs_on_the_schedulers_loop(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = starts_on.T()(scheduler_t, sender.T.of_f(get_running_loop))
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_the_senders_steppers_run_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    abstract_event_loop_list: list[asyncio.AbstractEventLoop] = []

    async def record(i: int) -> int:
        abstract_event_loop_list.append(asyncio.get_running_loop())
        return i + 1

    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = starts_on.T()(scheduler_t, just.T()(1) | then.T()(record) | then.T()(record))
    assert await connector.T.of_sender_t(sender_t) == 3
    assert abstract_event_loop_list == [abstract_event_loop, abstract_event_loop]


@pytest.mark.asyncio
async def test_steppers_after_starts_on_run_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    async def get_running_loop_of(i: int) -> asyncio.AbstractEventLoop:
        return asyncio.get_running_loop()

    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = starts_on.T()(scheduler_t, just.T()(1)) | then.T()(get_running_loop_of)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_starts_on_keeps_the_senders_type(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = starts_on.T()(scheduler_t, just.T()(1) | then.T()(to_str))
    typing.assert_type(sender_t, sender.T[str, state.non_empty.T])
    assert await connector.T.of_sender_t(sender_t) == '<1>'


@pytest.mark.asyncio
async def test_an_error_from_the_senders_f_reaches_its_errorer_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = starts_on.T()(scheduler_t, sender.T.of_f(fail) | upon_error.T()(recover))
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_await_raises_an_error_from_the_senders_f(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(starts_on.T()(scheduler_t, sender.T.of_f(fail)))


@pytest.mark.asyncio
async def test_starts_on_leaves_the_sender_unchanged(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = sender.T.of_f(get_running_loop)
    starts_on.T()(scheduler.T(abstract_event_loop=abstract_event_loop), sender_t)
    assert await connector.T.of_sender_t(sender_t) is asyncio.get_running_loop()
