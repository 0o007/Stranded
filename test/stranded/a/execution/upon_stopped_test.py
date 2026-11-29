import asyncio

import pytest

from stranded.a import F
from stranded.a.execution import connector, just, then, upon_error, upon_stopped


async def add_one(i: int) -> int:
    return i + 1


async def to_str(i: int) -> str:
    return f'<{i}>'


async def fail(i: int) -> int:
    raise ValueError(i)


async def stop(i: int) -> int:
    raise asyncio.CancelledError


async def recover(exception: Exception) -> int:
    return -1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def ten(cancelled_error: asyncio.CancelledError) -> int:
    return 10


async def stop_again(cancelled_error: asyncio.CancelledError) -> int:
    raise asyncio.CancelledError


async def fail_to_recover(cancelled_error: asyncio.CancelledError) -> int:
    raise KeyError


async def describe(cancelled_error: asyncio.CancelledError) -> str:
    return str(cancelled_error)


async def stop_with_message(i: int) -> int:
    raise asyncio.CancelledError(f'stopped at {i}')


class Abort(BaseException):
    pass


async def abort(i: int) -> int:
    raise Abort


def wait(event: asyncio.Event) -> F[[int], int]:
    async def f(i: int) -> int:
        await event.wait()
        return i

    return f


@pytest.mark.asyncio
async def test_value_passes_through_when_nothing_stops() -> None:
    sender_t = just.T()(1) | then.T()(add_one) | upon_stopped.T()(zero) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<2>'


@pytest.mark.asyncio
async def test_recovers_from_an_upstream_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<0>'


@pytest.mark.asyncio
async def test_handler_receives_the_cancelled_error() -> None:
    sender_t = just.T()(1) | then.T()(stop_with_message) | then.T()(to_str) | upon_stopped.T()(describe)
    assert await connector.T.of_sender_t(sender_t) == 'stopped at 1'


@pytest.mark.asyncio
async def test_skips_the_steppers_between_the_stop_and_the_handler() -> None:
    sender_t = just.T()(1) | then.T()(stop) | then.T()(add_one) | then.T()(add_one) | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_steppers_after_recovery_run() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(add_one) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<1>'


@pytest.mark.asyncio
async def test_only_the_first_handler_after_the_stop_runs() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | upon_stopped.T()(ten)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_does_not_catch_stops_after_it() -> None:
    sender_t = just.T()(1) | upon_stopped.T()(zero) | then.T()(stop)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_does_not_catch_its_own_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(stop_again)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_a_later_handler_catches_an_earlier_handlers_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(stop_again) | upon_stopped.T()(ten)
    assert await connector.T.of_sender_t(sender_t) == 10


@pytest.mark.asyncio
async def test_does_not_catch_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_stopped.T()(zero)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_does_not_catch_base_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(abort) | upon_stopped.T()(zero)
    with pytest.raises(Abort):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_handler_exception_reaches_a_later_upon_error() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(fail_to_recover) | upon_error.T()(recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
@pytest.mark.parametrize('upon_error_first', [True, False])
async def test_stop_passes_upon_error_and_exception_passes_upon_stopped(upon_error_first: bool) -> None:
    coordinator_t = (
        upon_error.T()(recover) | upon_stopped.T()(zero)
        if upon_error_first
        else upon_stopped.T()(zero) | upon_error.T()(recover)
    )
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(stop) | coordinator_t) == 0
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail) | coordinator_t) == -1


@pytest.mark.asyncio
async def test_recovers_when_the_awaiting_task_is_cancelled() -> None:
    event = asyncio.Event()
    sender_t = just.T()(1) | then.T()(wait(event)) | upon_stopped.T()(zero) | then.T()(to_str)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await asyncio.sleep(0)
    task.cancel()
    assert await task == '<0>'


@pytest.mark.asyncio
async def test_handler_receives_the_message_the_awaiting_task_was_cancelled_with() -> None:
    event = asyncio.Event()
    sender_t = just.T()(1) | then.T()(wait(event)) | then.T()(to_str) | upon_stopped.T()(describe)
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await asyncio.sleep(0)
    task.cancel('cancelled by the test')
    assert await task == 'cancelled by the test'


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_it_when_nothing_recovers() -> None:
    event = asyncio.Event()
    task = asyncio.ensure_future(connector.T.of_sender_t(just.T()(1) | then.T()(wait(event)) | then.T()(to_str)))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(to_str))
    assert [await connector_t for _ in range(3)] == ['<0>', '<0>', '<0>']
