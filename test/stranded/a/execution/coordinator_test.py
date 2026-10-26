import asyncio
import inspect
import threading
import typing

import pytest

from stranded.a.execution import coordinator, just, loop, receiver, schedule, sender, then, upon_error, when_all


async def add_one(i: int) -> int:
    return i + 1


async def to_str(i: int) -> str:
    return str(i)


async def fail(i: int) -> int:
    raise ValueError(i)


async def recover(exception: Exception) -> int:
    return -1


@pytest.mark.asyncio
async def test_just_sends_its_value() -> None:
    assert await just.T(1)() == 1


@pytest.mark.asyncio
async def test_sender_pipes_into_then() -> None:
    sender_created_t: sender.created.T[str] = just.T(1) | then.T(f=add_one) | then.T(f=to_str)
    assert await sender_created_t() == '2'


@pytest.mark.asyncio
async def test_coordinator_pipes_into_plain_function() -> None:
    receiver_created_t: receiver.created.T[int, str] = coordinator.created.T(f=add_one) | add_one | to_str
    assert await receiver_created_t(1) == '3'


@pytest.mark.asyncio
async def test_plain_function_pipes_into_coordinator_via_then() -> None:
    receiver_created_t: receiver.created.T[int, str] = add_one | then.T(f=coordinator.created.T(f=to_str))
    assert await receiver_created_t(1) == '2'


@pytest.mark.asyncio
async def test_coordinator_is_reusable() -> None:
    receiver_created_t = add_one | then.T(f=add_one)
    assert [await receiver_created_t(i) for i in range(3)] == [2, 3, 4]


@pytest.mark.asyncio
async def test_closures_compose_before_a_sender() -> None:
    coordinator_creating_t: coordinator.creating.T[int, str] = (
        then.T(f=add_one) | then.T(f=add_one) | then.T(f=to_str)
    )
    assert await (just.T(0) | coordinator_creating_t)() == '2'
    assert await (add_one | coordinator_creating_t)(0) == '3'


@pytest.mark.asyncio
async def test_upon_error_recovers() -> None:
    receiver_created_t = fail | upon_error.T(f=recover) | then.T(f=add_one)
    assert await receiver_created_t(1) == 0


@pytest.mark.asyncio
async def test_upon_error_passes_values_through() -> None:
    receiver_created_t = add_one | upon_error.T(f=recover)
    assert await receiver_created_t(1) == 2


@pytest.mark.asyncio
async def test_upon_error_skips_base_exceptions() -> None:
    class FooBaseException(BaseException): ...

    async def foo() -> int:
        raise FooBaseException()

    with pytest.raises(FooBaseException):
        await (foo | upon_error.T(f=recover))()


@pytest.mark.asyncio
async def test_errors_skip_then() -> None:
    called = False

    async def foo(i: int) -> int:
        nonlocal called
        called = True
        return i

    with pytest.raises(ValueError):
        await (fail | then.T(f=foo))(1)
    assert not called


@pytest.mark.asyncio
async def test_when_all_sends_every_value() -> None:
    sender_created_t = when_all.T((just.T(1), just.T(1) | then.T(f=add_one)))
    assert await sender_created_t() == (1, 2)


@pytest.mark.asyncio
async def test_when_all_raises_first_error_and_cancels_the_rest() -> None:
    event = asyncio.Event()
    cancelled = False

    async def foo() -> int:
        nonlocal cancelled
        try:
            await event.wait()
        except asyncio.CancelledError:
            cancelled = True
            raise
        return 0

    async def bar() -> int:
        raise ValueError()

    with pytest.raises(ValueError):
        await when_all.T((foo, bar))()
    assert cancelled


@pytest.mark.asyncio
async def test_schedule_on_running_loop() -> None:
    abstract_event_loop = asyncio.get_running_loop()
    sender_created_t = just.T(1) | schedule.T(executor_created_t=loop.T(abstract_event_loop))
    assert await sender_created_t() == 1


@pytest.mark.asyncio
async def test_schedule_on_another_loop() -> None:
    abstract_event_loop = asyncio.new_event_loop()
    thread = threading.Thread(target=abstract_event_loop.run_forever)
    thread.start()
    try:

        async def foo(i: int) -> tuple[int, threading.Thread]:
            return i, threading.current_thread()

        receiver_created_t = (
            add_one
            | then.T(f=foo)
            | schedule.T(executor_created_t=loop.T(abstract_event_loop))
        )
        assert await receiver_created_t(1) == (2, thread)
    finally:
        abstract_event_loop.call_soon_threadsafe(abstract_event_loop.stop)
        thread.join()
        abstract_event_loop.close()


@pytest.mark.asyncio
async def test_schedule_composes_as_a_closure() -> None:
    abstract_event_loop = asyncio.get_running_loop()
    coordinator_creating_t: coordinator.creating.T[int, str] = (
        schedule.T(executor_created_t=loop.T(abstract_event_loop)) | then.T(f=to_str)
    )
    assert await (add_one | coordinator_creating_t)(1) == '2'


@pytest.mark.asyncio
async def test_coordinator_is_a_coroutine_function() -> None:
    assert inspect.iscoroutinefunction(add_one | then.T(f=to_str))
    assert inspect.iscoroutinefunction(just.T(1))
    assert inspect.iscoroutinefunction(when_all.T(()))


def test_closure_is_not_callable() -> None:
    assert not callable(typing.cast(object, then.T(f=add_one)))
