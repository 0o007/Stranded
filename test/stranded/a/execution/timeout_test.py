import asyncio
import collections
import datetime
import threading
import typing

import pytest

from stranded.a.execution import (
    connector,
    just,
    just_error,
    scheduler,
    sender,
    then,
    timeout,
    timeouter,
    upon_error,
    upon_stopped,
    when_all,
)

SHORT_TIMEDELTA = datetime.timedelta(milliseconds=20)
LONG_TIMEDELTA = datetime.timedelta(seconds=5)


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


async def add_one(i: int) -> int:
    return i + 1


async def wait(i: int) -> int:
    await asyncio.Event().wait()
    return i


async def sleep(i: int) -> int:
    await asyncio.sleep(SHORT_TIMEDELTA.total_seconds() * 3)
    return i


async def minus_one(timeout_error: TimeoutError) -> int:
    return -1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


@pytest.mark.asyncio
async def test_a_sender_that_ends_in_time_keeps_its_value_and_type() -> None:
    sender_t = just.T()(1) | then.T()(add_one) | timeout.T()(LONG_TIMEDELTA)
    typing.assert_type(sender_t, sender.T[int])
    assert await connector.T.of_sender_t(sender_t) == 2


@pytest.mark.asyncio
async def test_timeout_returns_a_timeouter_of_the_timedelta() -> None:
    assert timeout.T()(LONG_TIMEDELTA) == timeouter.T(timedelta=LONG_TIMEDELTA)


@pytest.mark.asyncio
async def test_await_raises_timeout_error_when_the_sender_takes_too_long() -> None:
    sender_t = just.T()(1) | then.T()(wait) | timeout.T()(SHORT_TIMEDELTA)
    with pytest.raises(TimeoutError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_an_errorer_after_timeout_handles_the_timeout_error() -> None:
    sender_t = just.T()(1) | then.T()(wait) | timeout.T()(SHORT_TIMEDELTA)
    assert await connector.T.of_sender_t(sender_t | upon_error.T()(minus_one, a_type=TimeoutError)) == -1


@pytest.mark.asyncio
async def test_an_errorer_before_timeout_does_not_handle_the_timeout_error() -> None:
    sender_t = just.T()(1) | then.T()(wait) | upon_error.T()(minus_one, a_type=TimeoutError)
    with pytest.raises(TimeoutError):
        await connector.T.of_sender_t(sender_t | timeout.T()(SHORT_TIMEDELTA))


@pytest.mark.asyncio
async def test_a_timeout_stops_the_steppers_before_it() -> None:
    cancelled_error_list: list[asyncio.CancelledError] = []

    async def record(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError as cancelled_error:
            cancelled_error_list.append(cancelled_error)
            raise
        return i

    sender_t = just.T()(1) | then.T()(record) | then.T()(add_one) | timeout.T()(SHORT_TIMEDELTA)
    with pytest.raises(TimeoutError):
        await connector.T.of_sender_t(sender_t)
    assert len(cancelled_error_list) == 1


@pytest.mark.asyncio
async def test_a_stopper_before_timeout_recovers_from_the_stop() -> None:
    sender_t = just.T()(1) | then.T()(wait) | upon_stopped.T()(zero) | timeout.T()(SHORT_TIMEDELTA)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_steppers_after_timeout_are_not_timed() -> None:
    sender_t = just.T()(1) | timeout.T()(SHORT_TIMEDELTA) | then.T()(sleep)
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_an_error_before_timeout_passes_through() -> None:
    sender_t = just_error.T()(ValueError()) | timeout.T()(LONG_TIMEDELTA)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_raises_cancelled_error() -> None:
    started_event = asyncio.Event()

    async def start_and_wait(i: int) -> int:
        started_event.set()
        return await wait(i)

    sender_t = just.T()(1) | then.T()(start_and_wait) | timeout.T()(LONG_TIMEDELTA)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await started_event.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_the_shorter_of_two_timeouts_ends_the_sender() -> None:
    inner_sender_t = just.T()(1) | then.T()(wait) | timeout.T()(SHORT_TIMEDELTA)
    sender_t = inner_sender_t | upon_error.T()(minus_one, a_type=TimeoutError) | timeout.T()(LONG_TIMEDELTA)
    assert await connector.T.of_sender_t(sender_t) == -1
    outer_sender_t = just.T()(1) | then.T()(wait) | timeout.T()(LONG_TIMEDELTA) | timeout.T()(SHORT_TIMEDELTA)
    with pytest.raises(TimeoutError):
        await connector.T.of_sender_t(outer_sender_t)


@pytest.mark.asyncio
async def test_a_timeout_stops_steppers_on_a_schedulers_loop(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    stopped_event = threading.Event()

    async def record(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_event.set()
            raise
        return i

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(record)
    with pytest.raises(TimeoutError):
        await connector.T.of_sender_t(sender_t | timeout.T()(SHORT_TIMEDELTA))
    assert stopped_event.is_set()


@pytest.mark.asyncio
async def test_each_sender_of_when_all_has_its_own_timeout() -> None:
    slow_sender_t = just.T()(1) | then.T()(wait) | timeout.T()(SHORT_TIMEDELTA)
    sender_t = when_all.T()(
        just.T()(1) | timeout.T()(SHORT_TIMEDELTA),
        slow_sender_t | upon_error.T()(minus_one, a_type=TimeoutError),
    )
    assert await connector.T.of_sender_t(sender_t) == (1, -1)


@pytest.mark.asyncio
async def test_a_timeout_sender_is_reusable() -> None:
    timed_sender_t = just.T()(1) | then.T()(wait) | timeout.T()(SHORT_TIMEDELTA)
    sender_t = timed_sender_t | upon_error.T()(minus_one, a_type=TimeoutError)
    assert await connector.T.of_sender_t(sender_t) == -1
    assert await connector.T.of_sender_t(sender_t) == -1
