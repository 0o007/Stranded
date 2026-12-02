import asyncio
import typing

import pytest

from stranded.a.execution import (
    connector,
    just,
    just_error,
    just_stopped,
    sender,
    then,
    upon_error,
    upon_stopped,
    when_all,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def recover(exception: Exception) -> int:
    return -1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def total(is_tuple: tuple[int, ...]) -> int:
    return sum(is_tuple)


@pytest.mark.asyncio
async def test_await_returns_each_senders_value_in_order() -> None:
    sender_t = when_all.T()(just.T()(1), just.T()('a'), just.T()(1) | then.T()(to_str))
    typing.assert_type(sender_t, sender.T[tuple[int, str, str]])
    assert await connector.T.of_sender_t(sender_t) == (1, 'a', '<1>')


@pytest.mark.asyncio
async def test_await_of_no_senders_returns_an_empty_tuple() -> None:
    sender_t = when_all.T()()
    typing.assert_type(sender_t, sender.T[tuple[()]])
    assert await connector.T.of_sender_t(sender_t) == ()


@pytest.mark.asyncio
async def test_each_count_of_senders_keeps_each_type() -> None:
    typing.assert_type(when_all.T()(just.T()(1)), sender.T[tuple[int]])
    typing.assert_type(when_all.T()(just.T()(1), just.T()('a')), sender.T[tuple[int, str]])
    typing.assert_type(
        when_all.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a')),
        sender.T[tuple[int, str, float, bytes]],
    )
    sender_t = when_all.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a'), just.T()(None))
    typing.assert_type(sender_t, sender.T[tuple[int, str, float, bytes, None]])
    assert await connector.T.of_sender_t(sender_t) == (1, 'a', 1.0, b'a', None)


@pytest.mark.asyncio
async def test_many_senders_of_one_type_give_a_tuple_of_any_length() -> None:
    sender_t = when_all.T()(*(just.T()(i) for i in range(10)))
    typing.assert_type(sender_t, sender.T[tuple[int, ...]])
    assert await connector.T.of_sender_t(sender_t) == tuple(range(10))


@pytest.mark.asyncio
async def test_steppers_after_when_all_take_the_tuple() -> None:
    sender_t = when_all.T()(*(just.T()(i) for i in range(4))) | then.T()(total)
    assert await connector.T.of_sender_t(sender_t) == 6


@pytest.mark.asyncio
async def test_the_senders_run_at_the_same_time() -> None:
    barrier = asyncio.Barrier(3)

    async def wait(i: int) -> int:
        await barrier.wait()
        return i

    sender_t = when_all.T()(*(just.T()(i) | then.T()(wait) for i in range(3)))
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == (0, 1, 2)


@pytest.mark.asyncio
async def test_await_raises_the_error_of_a_sender() -> None:
    value_error = ValueError()
    with pytest.raises(ValueError) as exception_info:
        await connector.T.of_sender_t(when_all.T()(just.T()(1), just_error.T()(value_error)))
    assert exception_info.value is value_error


@pytest.mark.asyncio
async def test_an_error_stops_the_other_senders() -> None:
    stopped_list: list[int] = []

    async def wait(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(i)
            raise
        return i

    async def fail(i: int) -> int:
        await asyncio.sleep(0)
        raise ValueError

    sender_t = when_all.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(fail), just.T()(3) | then.T()(wait))
    with pytest.raises(ValueError):
        await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5)
    assert sorted(stopped_list) == [1, 3]


@pytest.mark.asyncio
async def test_await_raises_the_cancelled_error_of_a_stopped_sender() -> None:
    cancelled_error = asyncio.CancelledError()

    async def stop(i: int) -> int:
        raise cancelled_error

    with pytest.raises(asyncio.CancelledError) as exception_info:
        await connector.T.of_sender_t(when_all.T()(just.T()(1), just.T()(2) | then.T()(stop)))
    assert exception_info.value is cancelled_error


@pytest.mark.asyncio
async def test_a_stop_stops_the_other_senders() -> None:
    stopped_list: list[int] = []

    async def wait(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(i)
            raise
        return i

    async def stop(i: int) -> int:
        await asyncio.sleep(0)
        raise asyncio.CancelledError

    sender_t = when_all.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(stop))
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5)
    assert stopped_list == [1]


@pytest.mark.asyncio
async def test_an_errorer_after_when_all_handles_the_error_of_a_sender() -> None:
    sender_t = when_all.T()(just.T()(1), just_error.T()(ValueError())) | upon_error.T()(recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_a_stopper_after_when_all_handles_the_stop_of_a_sender() -> None:
    sender_t = when_all.T()(just.T()(1), just_stopped.T()()) | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_a_sender_that_recovers_does_not_stop_the_others() -> None:
    sender_t = when_all.T()(just.T()(1), just_error.T()(ValueError()) | upon_error.T()(recover))
    assert await connector.T.of_sender_t(sender_t) == (1, -1)


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_every_sender() -> None:
    started_event = asyncio.Event()
    stopped_list: list[int] = []

    async def wait(i: int) -> int:
        started_event.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(i)
            raise
        return i

    sender_t = when_all.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(wait))
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await started_event.wait()
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert sorted(stopped_list) == [1, 2]


@pytest.mark.asyncio
async def test_a_when_all_sender_is_reusable() -> None:
    sender_t = when_all.T()(just.T()(1), just.T()('a'))
    assert await connector.T.of_sender_t(sender_t) == (1, 'a')
    assert await connector.T.of_sender_t(sender_t) == (1, 'a')
