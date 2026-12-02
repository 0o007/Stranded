import asyncio
import collections
import threading
import typing

import pytest

from stranded.a.execution import (
    connector,
    continues_on,
    coordinator,
    just,
    scheduler,
    sender,
    then,
    upon_error,
    upon_stopped,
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


async def to_str(i: int) -> str:
    return f'<{i}>'


async def fail(i: int) -> int:
    raise ValueError(i)


async def stop(i: int) -> int:
    raise asyncio.CancelledError


async def get_running_loop(o: object) -> asyncio.AbstractEventLoop:
    return asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_steppers_after_continues_on_run_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = just.T()(1) | continues_on.T()(scheduler_t) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_steppers_before_continues_on_run_on_the_awaiting_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = just.T()(1) | then.T()(get_running_loop) | continues_on.T()(scheduler_t)
    assert await connector.T.of_sender_t(sender_t) is asyncio.get_running_loop()


@pytest.mark.asyncio
async def test_continues_on_keeps_the_senders_type(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = just.T()(1) | continues_on.T()(scheduler_t)
    typing.assert_type(sender_t, sender.T[int])
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_an_error_before_continues_on_reaches_an_errorer_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = just.T()(1) | then.T()(fail) | continues_on.T()(scheduler_t)
    loop_or_int_sender_t = sender_t | upon_error.T()(get_running_loop)
    assert await connector.T.of_sender_t(loop_or_int_sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_a_stop_before_continues_on_reaches_a_stopper_on_the_schedulers_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = just.T()(1) | then.T()(stop) | continues_on.T()(scheduler_t)
    loop_or_int_sender_t = sender_t | upon_stopped.T()(get_running_loop)
    assert await connector.T.of_sender_t(loop_or_int_sender_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_a_coordinator_before_continues_on_keeps_its_type(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    coordinator_t = then.T()(to_str) | continues_on.T()(scheduler_t)
    typing.assert_type(coordinator_t, coordinator.T[int, str])
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) == '<1>'


@pytest.mark.asyncio
async def test_a_coordinator_after_continues_on_keeps_its_type(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    coordinator_t = continues_on.T()(scheduler_t) | then.T()(get_running_loop)
    typing.assert_type(coordinator_t, coordinator.T[object, asyncio.AbstractEventLoop])
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_an_errorer_coordinator_around_continues_on_keeps_its_type(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    scheduler_t = scheduler.T(abstract_event_loop=abstract_event_loop)
    before_coordinator_t = upon_error.T()(get_running_loop) | continues_on.T()(scheduler_t)
    after_coordinator_t = continues_on.T()(scheduler_t) | upon_error.T()(get_running_loop)
    typing.assert_type(before_coordinator_t, coordinator.T[Exception, asyncio.AbstractEventLoop])
    typing.assert_type(after_coordinator_t, coordinator.T[Exception, asyncio.AbstractEventLoop])
    sender_t = just.T()(1) | then.T()(fail)
    assert await connector.T.of_sender_t(sender_t | before_coordinator_t) is asyncio.get_running_loop()
    assert await connector.T.of_sender_t(sender_t | after_coordinator_t) is abstract_event_loop


@pytest.mark.asyncio
async def test_continues_on_coordinators_move_the_steppers_there_and_back(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    abstract_event_loop_list: list[asyncio.AbstractEventLoop] = []

    async def record(i: int) -> int:
        abstract_event_loop_list.append(asyncio.get_running_loop())
        return i + 1

    there_coordinator_t = continues_on.T()(scheduler.T(abstract_event_loop=abstract_event_loop))
    back_coordinator_t = continues_on.T()(scheduler.T(abstract_event_loop=asyncio.get_running_loop()))
    coordinator_t = there_coordinator_t | then.T()(record) | back_coordinator_t | then.T()(record)
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) == 3
    assert abstract_event_loop_list == [abstract_event_loop, asyncio.get_running_loop()]


@pytest.mark.asyncio
async def test_two_continues_on_coordinators_join(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    there_coordinator_t = continues_on.T()(scheduler.T(abstract_event_loop=abstract_event_loop))
    back_coordinator_t = continues_on.T()(scheduler.T(abstract_event_loop=asyncio.get_running_loop()))
    sender_t = just.T()(1) | (there_coordinator_t | back_coordinator_t) | then.T()(get_running_loop)
    assert await connector.T.of_sender_t(sender_t) is asyncio.get_running_loop()
