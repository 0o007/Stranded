import asyncio
import datetime
import typing

import pytest

from stranded.a.execution import (
    connector,
    just,
    just_error,
    just_stopped,
    schedule_after,
    scheduler,
    sender,
    then,
    upon_error,
    upon_stopped,
    when_any,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def wait(i: int) -> int:
    await asyncio.Event().wait()
    return i


async def tick(i: int) -> int:
    await asyncio.sleep(0)
    return i


async def recover(exception: Exception) -> int:
    return -1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


@pytest.mark.asyncio
async def test_await_returns_the_value_of_the_first_sender_to_end() -> None:
    sender_t = when_any.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(tick), just.T()(3) | then.T()(wait))
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 2


@pytest.mark.asyncio
async def test_senders_of_other_types_give_a_sender_of_their_union() -> None:
    sender_t = when_any.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(to_str))
    typing.assert_type(sender_t, sender.T[int | str])
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == '<2>'


@pytest.mark.asyncio
async def test_each_count_of_senders_keeps_each_type() -> None:
    typing.assert_type(when_any.T()(just.T()(1)), sender.T[int])
    typing.assert_type(when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0)), sender.T[int | str | float])
    typing.assert_type(
        when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a')),
        sender.T[int | str | float | bytes],
    )
    sender_t = when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a'), just.T()(None))
    typing.assert_type(sender_t, sender.T[int | str | float | bytes | None])
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_many_senders_of_one_type_give_a_sender_of_that_type() -> None:
    waiting_sender_ts = (just.T()(i) | then.T()(wait) for i in range(1, 9))
    sender_t = when_any.T()(just.T()(0) | then.T()(wait), *waiting_sender_ts, just.T()(9))
    typing.assert_type(sender_t, sender.T[int])
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 9


@pytest.mark.asyncio
async def test_the_first_sender_to_end_stops_the_others() -> None:
    stopped_list: list[int] = []

    async def record(i: int) -> int:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(i)
            raise
        return i

    sender_t = when_any.T()(
        just.T()(1) | then.T()(record),
        just.T()(2) | then.T()(tick),
        just.T()(3) | then.T()(record),
    )
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 2
    assert sorted(stopped_list) == [1, 3]


@pytest.mark.asyncio
async def test_await_raises_the_error_of_the_first_sender_to_end() -> None:
    value_error = ValueError()
    sender_t = when_any.T()(just.T()(1) | then.T()(wait), just_error.T()(value_error))
    with pytest.raises(ValueError) as exception_info:
        await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5)
    assert exception_info.value is value_error


@pytest.mark.asyncio
async def test_an_errorer_after_when_any_handles_the_error() -> None:
    sender_t = when_any.T()(just.T()(1) | then.T()(wait), just_error.T()(ValueError())) | upon_error.T()(recover)
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == -1


@pytest.mark.asyncio
async def test_a_sender_that_stops_does_not_end_when_any() -> None:
    sender_t = when_any.T()(just_stopped.T()(), just.T()(2) | then.T()(tick) | then.T()(tick))
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 2


@pytest.mark.asyncio
async def test_await_raises_the_first_cancelled_error_when_every_sender_stops() -> None:
    cancelled_error = asyncio.CancelledError()

    async def stop(i: int) -> int:
        raise cancelled_error

    sender_t = when_any.T()(just.T()(1) | then.T()(stop), just_stopped.T()())
    with pytest.raises(asyncio.CancelledError) as exception_info:
        await connector.T.of_sender_t(sender_t)
    assert exception_info.value is cancelled_error


@pytest.mark.asyncio
async def test_a_stopper_after_when_any_handles_every_sender_stopping() -> None:
    sender_t = when_any.T()(just_stopped.T()(), just_stopped.T()()) | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_cancelling_the_awaiting_task_stops_every_sender() -> None:
    started_event = asyncio.Event()
    stopped_list: list[int] = []

    async def record(i: int) -> int:
        started_event.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped_list.append(i)
            raise
        return i

    sender_t = when_any.T()(just.T()(1) | then.T()(record), just.T()(2) | then.T()(record))
    task = asyncio.ensure_future(connector.T.of_sender_t(sender_t))
    await started_event.wait()
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert sorted(stopped_list) == [1, 2]


@pytest.mark.asyncio
async def test_when_any_with_schedule_after_times_a_sender_out() -> None:
    async def time_out(none: None) -> int:
        raise TimeoutError

    scheduler_t = scheduler.T(abstract_event_loop=asyncio.get_running_loop())
    timer_sender_t = schedule_after.T()(scheduler_t, datetime.timedelta(milliseconds=20)) | then.T()(time_out)
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(connector.T.of_sender_t(when_any.T()(just.T()(1) | then.T()(wait), timer_sender_t)), 5)
    assert await connector.T.of_sender_t(when_any.T()(just.T()(1) | then.T()(tick), timer_sender_t)) == 1


@pytest.mark.asyncio
async def test_a_when_any_sender_is_reusable() -> None:
    sender_t = when_any.T()(just.T()(1) | then.T()(wait), just.T()(2) | then.T()(tick))
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 2
    assert await asyncio.wait_for(connector.T.of_sender_t(sender_t), 5) == 2
