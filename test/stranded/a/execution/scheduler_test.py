import asyncio
import collections
import sys
import threading

import pytest

from stranded.a.execution import (
    connector,
    just,
    receiver,
    scheduler,
    then,
    upon_error,
    upon_stopped,
    valuer,
)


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


async def fail(i: int) -> int:
    raise ValueError(i)


async def stop(i: int) -> int:
    raise asyncio.CancelledError


async def get_running_loop(o: object) -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_steppers_after_a_scheduler_run_on_its_loop(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_steppers_before_a_scheduler_run_on_the_awaiting_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    abstract_event_loop_list: list[asyncio.AbstractEventLoop] = []

    async def record(i: int) -> int:
        abstract_event_loop_list.append(asyncio.get_running_loop())
        return i

    sender_t = just.T()(1) | then.T()(record)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(record)
    assert await connector.T.of_sender_t(sender_t) == 1
    assert abstract_event_loop_list == [asyncio.get_running_loop(), abstract_event_loop]


@pytest.mark.asyncio
async def test_await_returns_the_value_from_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(add_one)
    assert await connector.T.of_sender_t(sender_t) == 2


@pytest.mark.asyncio
async def test_a_scheduler_as_the_last_stepper_returns_the_value(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop)
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_an_error_before_a_scheduler_reaches_an_errorer_on_its_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) | then.T()(fail)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
    loop_or_int_sender_t = sender_t | upon_error.T()(get_running_loop)
    assert await connector.T.of_sender_t(loop_or_int_sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_a_stop_before_a_scheduler_reaches_a_stopper_on_its_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) | then.T()(stop)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
    loop_or_int_sender_t = sender_t | upon_stopped.T()(get_running_loop)
    assert await connector.T.of_sender_t(loop_or_int_sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_a_stopper_after_a_scheduler_runs_while_the_cancelled_error_is_handled(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    async def describe(cancelled_error: asyncio.CancelledError) -> bool:
        return sys.exception() is cancelled_error

    sender_t = just.T()(1) | then.T()(stop)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
    bool_or_int_sender_t = sender_t | upon_stopped.T()(describe)
    assert await connector.T.of_sender_t(bool_or_int_sender_t) is True


@pytest.mark.asyncio
async def test_await_raises_an_error_from_before_a_scheduler(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = just.T()(1) | then.T()(fail)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t + scheduler.T(abstract_event_loop=abstract_event_loop))


@pytest.mark.asyncio
async def test_await_raises_an_error_from_after_a_scheduler(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(fail)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_await_raises_cancelled_error_from_before_a_scheduler(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) | then.T()(stop)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t + scheduler.T(abstract_event_loop=abstract_event_loop))


@pytest.mark.asyncio
async def test_await_raises_cancelled_error_from_after_a_scheduler(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(stop)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_an_errorer_before_a_scheduler_does_not_catch_a_later_stepper(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    async def recover(exception: Exception) -> int:
        return -1

    sender_t = just.T()(1) | upon_error.T()(recover)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(fail)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_schedulers_move_the_steppers_there_and_back(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    abstract_event_loop_list: list[asyncio.AbstractEventLoop] = []

    async def record(i: int) -> int:
        abstract_event_loop_list.append(asyncio.get_running_loop())
        return i + 1

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(record)
    sender_t = sender_t + scheduler.T(abstract_event_loop=asyncio.get_running_loop()) | then.T()(record)
    assert await connector.T.of_sender_t(sender_t) == 3
    assert abstract_event_loop_list == [abstract_event_loop, asyncio.get_running_loop()]


@pytest.mark.asyncio
async def test_a_scheduler_of_the_awaiting_loop_runs_the_steppers_on_it() -> None:
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=asyncio.get_running_loop()) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_a_scheduler_adds_to_a_receiver(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    receiver_t = valuer.T(f=get_running_loop) + receiver.T[asyncio.AbstractEventLoop, asyncio.AbstractEventLoop].of()
    scheduled_receiver_t = scheduler.T(abstract_event_loop=abstract_event_loop) + receiver_t
    assert await (just.T()(1) | scheduled_receiver_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_adding_a_scheduler_leaves_the_sender_and_the_receiver_unchanged(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1)
    receiver_t = valuer.T(f=get_running_loop) + receiver.T[asyncio.AbstractEventLoop, asyncio.AbstractEventLoop].of()
    sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
    scheduler.T(abstract_event_loop=abstract_event_loop) + receiver_t
    assert await connector.T.of_sender_t(sender_t) == 1
    assert await (just.T()(1) | receiver_t) is asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_the_steppers_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    started_event = threading.Event()
    stopped_event = threading.Event()

    async def wait(i: int) -> int:
        started_event.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_event.set()
            raise
        return i

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(wait)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    assert await asyncio.to_thread(started_event.wait, 5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert await asyncio.to_thread(stopped_event.wait, 5)
