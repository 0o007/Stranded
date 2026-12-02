import asyncio
import collections
import threading

import pytest

from stranded.a.execution import connector, schedule, scheduler, then, upon_error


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


async def get_running_loop(o: object) -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


async def fail(none: None) -> int:
    raise ValueError


async def is_none(none: None) -> bool:
    return none is None


@pytest.mark.asyncio
async def test_schedule_sends_none(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = schedule.T()(scheduler.T(abstract_event_loop=abstract_event_loop)) | then.T()(is_none)
    assert await connector.T.of_sender_t(sender_t) is True


@pytest.mark.asyncio
async def test_steppers_after_schedule_run_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = schedule.T()(scheduler.T(abstract_event_loop=abstract_event_loop)) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_an_error_after_schedule_reaches_an_errorer_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = schedule.T()(scheduler.T(abstract_event_loop=abstract_event_loop)) | then.T()(fail)
    loop_or_int_sender_t = sender_t | upon_error.T()(get_running_loop)
    assert await connector.T.of_sender_t(loop_or_int_sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_schedule_of_the_awaiting_loop_runs_the_steppers_on_it() -> None:
    sender_t = schedule.T()(scheduler.T(abstract_event_loop=asyncio.get_running_loop())) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_a_schedule_sender_is_reusable(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = schedule.T()(scheduler.T(abstract_event_loop=abstract_event_loop)) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop
