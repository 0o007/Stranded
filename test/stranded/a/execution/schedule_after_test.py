import asyncio
import collections
import datetime
import threading
import time

import pytest

from stranded.a.execution import connector, schedule_after, scheduler, then, upon_stopped

TIMEDELTA = datetime.timedelta(milliseconds=30)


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


async def is_none(none: None) -> bool:
    return none is None


@pytest.mark.asyncio
async def test_schedule_after_sends_none() -> None:
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    sender_t = schedule_after.T()(scheduler_t, datetime.timedelta()) | then.T()(is_none)
    assert await connector.T.of_sender_t(sender_t) is True


@pytest.mark.asyncio
async def test_steppers_after_schedule_after_run_after_the_timedelta() -> None:
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    sender_t = schedule_after.T()(scheduler_t, TIMEDELTA) | then.T()(is_none)
    monotonic = time.monotonic()
    assert await connector.T.of_sender_t(sender_t) is True
    assert time.monotonic() - monotonic >= TIMEDELTA.total_seconds()


@pytest.mark.asyncio
async def test_steppers_after_schedule_after_run_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = schedule_after.T()(scheduler_t, TIMEDELTA) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_the_wait(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = schedule_after.T()(scheduler_t, datetime.timedelta(seconds=30)) | then.T()(get_running_loop)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t | upon_stopped.T()(get_running_loop)))
    await asyncio.sleep(TIMEDELTA.total_seconds())
    task.cancel()
    assert await asyncio.wait_for(task, 5) is abstract_event_loop


@pytest.mark.asyncio
async def test_a_schedule_after_sender_is_reusable() -> None:
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    sender_t = schedule_after.T()(scheduler_t, datetime.timedelta()) | then.T()(is_none)
    assert await connector.T.of_sender_t(sender_t) is True
    assert await connector.T.of_sender_t(sender_t) is True
