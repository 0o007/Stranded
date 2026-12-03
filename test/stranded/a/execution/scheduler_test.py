import asyncio
import collections
import contextvars
import sys
import threading
import typing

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


def run_forever() -> collections.abc.Iterator[asyncio.AbstractEventLoop]:
    abstract_event_loop = asyncio.new_event_loop()
    thread = threading.Thread(target=abstract_event_loop.run_forever)
    thread.start()
    try:
        yield abstract_event_loop
    finally:
        abstract_event_loop.call_soon_threadsafe(abstract_event_loop.stop)
        thread.join()
        abstract_event_loop.close()


abstract_event_loop = pytest.fixture()(run_forever)
other_abstract_event_loop = pytest.fixture()(run_forever)


class Abort(BaseException):
    pass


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
    log_capture_fixture: pytest.LogCaptureFixture,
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
    assert log_capture_fixture.records == []


@pytest.mark.asyncio
async def test_a_stopper_on_the_schedulers_loop_recovers_from_cancelling_the_awaiting_task(
    abstract_event_loop: asyncio.AbstractEventLoop,
    log_capture_fixture: pytest.LogCaptureFixture,
) -> None:
    started_event = threading.Event()

    async def wait(i: int) -> int:
        started_event.set()
        await asyncio.Event().wait()
        return i

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(wait)
    loop_or_int_sender_t = sender_t | upon_stopped.T()(get_running_loop)
    task = asyncio.ensure_future(connector.T.of_sender_t(loop_or_int_sender_t))
    assert await asyncio.to_thread(started_event.wait, 5)
    task.cancel()
    assert await task is abstract_event_loop
    assert log_capture_fixture.records == []


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_a_stepper_scheduled_back_onto_its_loop(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    started_event = asyncio.Event()

    async def wait(i: int) -> int:
        started_event.set()
        await asyncio.Event().wait()
        return i

    there_sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = there_sender_t + scheduler.T(abstract_event_loop=asyncio.get_running_loop()) | then.T()(wait)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await started_event.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_each_cancel_of_the_awaiting_task_stops_one_stepper(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    started_semaphore = threading.Semaphore(0)

    async def wait(o: object) -> int:
        started_semaphore.release()
        await asyncio.Event().wait()
        return 0

    async def wait_again(cancelled_error: asyncio.CancelledError) -> int:
        return await wait(cancelled_error)

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(wait)
    sender_t = sender_t | upon_stopped.T()(wait_again)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    assert await asyncio.to_thread(started_semaphore.acquire, timeout=5)
    task.cancel()
    assert await asyncio.to_thread(started_semaphore.acquire, timeout=5)
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_a_scheduler_hands_the_steppers_to_the_next_loop_while_the_awaiting_loop_is_blocked(
    abstract_event_loop: asyncio.AbstractEventLoop,
    other_abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    awaiting_abstract_event_loop = asyncio.get_running_loop()
    blocked_event = threading.Event()
    reached_event = threading.Event()
    reached_list: list[bool] = []

    def block() -> None:
        blocked_event.set()
        reached_list.append(reached_event.wait(5))

    async def block_the_awaiting_loop(i: int) -> int:
        awaiting_abstract_event_loop.call_soon_threadsafe(block)
        assert await asyncio.to_thread(blocked_event.wait, 5)
        return i

    async def reach(i: int) -> asyncio.AbstractEventLoop:
        reached_event.set()
        return asyncio.get_running_loop()

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(block_the_awaiting_loop)
    loop_sender_t = sender_t + scheduler.T(abstract_event_loop=other_abstract_event_loop) | then.T()(reach)
    assert await connector.T.of_sender_t(loop_sender_t) is other_abstract_event_loop
    assert reached_list == [True]


@pytest.mark.asyncio
async def test_a_scheduler_of_the_running_loop_goes_through_its_queue() -> None:
    s_list: list[str] = []

    async def record(i: int) -> int:
        s_list.append('stepper')
        return i

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=asyncio.get_running_loop()) | then.T()(record)
    asyncio.get_running_loop().call_soon(s_list.append, 'callback')
    assert await connector.T.of_sender_t(sender_t) == 1
    assert s_list == ['callback', 'stepper']


@pytest.mark.asyncio
async def test_steppers_after_a_scheduler_see_context_variables_set_before_it(
    abstract_event_loop: asyncio.AbstractEventLoop,
    other_abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    context_var: contextvars.ContextVar[int] = contextvars.ContextVar('context_var', default=0)

    async def add(i: int) -> int:
        context_var.set(context_var.get() + i)
        return context_var.get()

    sender_t = just.T()(1) | then.T()(add)
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(add)
    sender_t = sender_t + scheduler.T(abstract_event_loop=other_abstract_event_loop) | then.T()(add)
    assert await connector.T.of_sender_t(sender_t) == 4


@pytest.mark.asyncio
async def test_await_raises_a_base_exception_from_after_a_scheduler(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    async def abort(i: int) -> int:
        raise Abort

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(abort)
    with pytest.raises(Abort):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_a_steppers_loop_runs_one_task_however_many_schedulers_came_before(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    async def count(i: int) -> int:
        return len(typing.cast(set[asyncio.Task[object]], asyncio.all_tasks()))

    sender_t = just.T()(1)
    for _ in range(100):
        sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
        sender_t = sender_t + scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(count)
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_await_runs_many_schedulers_of_the_running_loop_without_recursion() -> None:
    sender_t = just.T()(1)
    for _ in range(10_000):
        sender_t = sender_t + scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    assert await connector.T.of_sender_t(sender_t | then.T()(add_one)) == 2


@pytest.mark.asyncio
async def test_await_runs_many_schedulers_of_other_loops_without_recursion(
    abstract_event_loop: asyncio.AbstractEventLoop,
    other_abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    sender_t = just.T()(1)
    for _ in range(1_000):
        sender_t = sender_t + scheduler.T(abstract_event_loop=abstract_event_loop)
        sender_t = sender_t + scheduler.T(abstract_event_loop=other_abstract_event_loop)
    assert await connector.T.of_sender_t(sender_t | then.T()(add_one)) == 2


@pytest.mark.asyncio
async def test_a_cancel_follows_the_steppers_to_the_loop_they_moved_to(
    abstract_event_loop: asyncio.AbstractEventLoop,
    other_abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    blocked_event = threading.Event()
    released_event = threading.Event()
    stopped_list: list[asyncio.AbstractEventLoop] = []

    async def block(i: int) -> int:
        blocked_event.set()
        released_event.wait(5)
        return i

    async def wait(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(asyncio.get_running_loop())
            raise
        return i

    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop) | then.T()(block)
    sender_t = sender_t + scheduler.T(abstract_event_loop=other_abstract_event_loop) | then.T()(wait)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    assert await asyncio.to_thread(blocked_event.wait, 5)
    task.cancel()
    for _ in range(3):
        await asyncio.sleep(0)
    released_event.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert stopped_list == [other_abstract_event_loop]


@pytest.mark.asyncio
async def test_await_raises_when_a_schedulers_loop_is_closed() -> None:
    closed_abstract_event_loop = asyncio.new_event_loop()
    closed_abstract_event_loop.close()
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=closed_abstract_event_loop)
    with pytest.raises(RuntimeError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_await_raises_when_a_later_schedulers_loop_is_closed(
    abstract_event_loop: asyncio.AbstractEventLoop,
) -> None:
    closed_abstract_event_loop = asyncio.new_event_loop()
    closed_abstract_event_loop.close()
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop)
    with pytest.raises(RuntimeError):
        await connector.T.of_sender_t(sender_t + scheduler.T(abstract_event_loop=closed_abstract_event_loop))


@pytest.mark.asyncio
async def test_an_errorer_does_not_handle_a_closed_loop(abstract_event_loop: asyncio.AbstractEventLoop) -> None:
    closed_abstract_event_loop = asyncio.new_event_loop()
    closed_abstract_event_loop.close()
    sender_t = just.T()(1) + scheduler.T(abstract_event_loop=abstract_event_loop)
    sender_t = sender_t + scheduler.T(abstract_event_loop=closed_abstract_event_loop)
    loop_or_int_sender_t = sender_t | upon_error.T()(get_running_loop)
    with pytest.raises(RuntimeError):
        await connector.T.of_sender_t(loop_or_int_sender_t)
