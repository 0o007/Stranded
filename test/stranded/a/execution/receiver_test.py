import asyncio
import sys
import typing

import pytest

from stranded.a.execution import valuer, errorer, just, receiver, scheduler, stopper


async def add_one(i: int) -> int:
    return i + 1


async def to_str(i: int) -> str:
    return f'<{i}>'


async def bracket(s: str) -> str:
    return f'[{s}]'


async def fail(i: int) -> int:
    raise ValueError(i)


async def stop(i: int) -> int:
    raise asyncio.CancelledError


async def recover(exception: Exception) -> int:
    return -1


async def recover_key_error(key_error: KeyError) -> int:
    return -2


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def describe(cancelled_error: asyncio.CancelledError) -> str:
    return str(sys.exception())


async def show(int_or_str: int | str) -> str:
    return repr(int_or_str)


async def reraise(cancelled_error: asyncio.CancelledError) -> int:
    raise


class Abort(BaseException):
    pass


async def abort(i: int) -> int:
    raise Abort


def test_empty_receiver_completes_on_every_channel() -> None:
    receiver_t = receiver.T[int, int].of()
    assert receiver_t.set_value(1) is None
    assert receiver_t.set_error(ValueError()) is None
    assert receiver_t.set_stopped(asyncio.CancelledError()) is None


@pytest.mark.asyncio
async def test_set_value_returns_the_valuer_stepper_and_the_receiver_after_it() -> None:
    tail_receiver_t = receiver.T[int, int].of()
    f_receiver_t_scheduler_t_or_none_tuple = (valuer.T(f=add_one) + tail_receiver_t).set_value(1)
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    f, receiver_t, scheduler_t_or_none = f_receiver_t_scheduler_t_or_none_tuple
    assert scheduler_t_or_none is None
    assert await f() == 2
    assert receiver_t is tail_receiver_t


@pytest.mark.asyncio
async def test_set_error_returns_the_errorer_stepper_and_the_receiver_after_it() -> None:
    tail_receiver_t = receiver.T[int, int].of()
    errorer_receiver_t = errorer.T(a_type=Exception, f=recover) + tail_receiver_t
    f_receiver_t_scheduler_t_or_none_tuple = errorer_receiver_t.set_error(ValueError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    f, receiver_t, scheduler_t_or_none = f_receiver_t_scheduler_t_or_none_tuple
    assert scheduler_t_or_none is None
    assert await f() == -1
    assert receiver_t is tail_receiver_t


@pytest.mark.asyncio
async def test_set_stopped_returns_the_stopper_stepper_and_the_receiver_after_it() -> None:
    tail_receiver_t = receiver.T[int, int].of()
    f_receiver_t_scheduler_t_or_none_tuple = (stopper.T(f=zero) + tail_receiver_t).set_stopped(asyncio.CancelledError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    f, receiver_t, scheduler_t_or_none = f_receiver_t_scheduler_t_or_none_tuple
    assert scheduler_t_or_none is None
    assert await f() == 0
    assert receiver_t is tail_receiver_t


@pytest.mark.asyncio
async def test_set_stopped_runs_the_stopper_stepper_while_the_cancelled_error_is_handled() -> None:
    f_receiver_t_scheduler_t_or_none_tuple = (stopper.T(f=describe) + receiver.T[str, str].of()).set_stopped(
        asyncio.CancelledError('stopped')
    )
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == 'stopped'


@pytest.mark.asyncio
async def test_set_stopped_lets_the_stopper_stepper_re_raise_the_cancelled_error() -> None:
    cancelled_error = asyncio.CancelledError()
    stopper_receiver_t = stopper.T(f=reraise) + receiver.T[int, int].of()
    f_receiver_t_scheduler_t_or_none_tuple = stopper_receiver_t.set_stopped(cancelled_error)
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    with pytest.raises(asyncio.CancelledError) as exception_info:
        await f_receiver_t_scheduler_t_or_none_tuple[0]()
    assert exception_info.value is cancelled_error


def test_each_channel_skips_the_other_channels_steppers() -> None:
    valuer_receiver_t = valuer.T(f=add_one) + receiver.T[int, int].of()
    assert valuer_receiver_t.set_error(ValueError()) is None
    assert valuer_receiver_t.set_stopped(asyncio.CancelledError()) is None
    errorer_receiver_t = errorer.T(a_type=Exception, f=recover) + receiver.T[int, int].of()
    assert errorer_receiver_t.set_value(1) is None
    assert errorer_receiver_t.set_stopped(asyncio.CancelledError()) is None
    stopper_receiver_t = stopper.T(f=zero) + receiver.T[int, int].of()
    assert stopper_receiver_t.set_value(1) is None
    assert stopper_receiver_t.set_error(ValueError()) is None


@pytest.mark.asyncio
async def test_each_channel_reaches_its_stepper_past_the_other_channels_steppers() -> None:
    tail_receiver_t = receiver.T[int, int].of()
    valuer_receiver_t = valuer.T(f=add_one) + tail_receiver_t
    errorer_receiver_t = errorer.T(a_type=Exception, f=recover) + valuer_receiver_t
    stopper_receiver_t = stopper.T(f=zero) + errorer_receiver_t
    receiver_t = valuer.T(f=add_one) + stopper_receiver_t

    f_receiver_t_scheduler_t_or_none_tuple = stopper_receiver_t.set_value(1)
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == 2
    assert f_receiver_t_scheduler_t_or_none_tuple[1] is tail_receiver_t

    f_receiver_t_scheduler_t_or_none_tuple = receiver_t.set_error(ValueError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == -1
    assert f_receiver_t_scheduler_t_or_none_tuple[1] is valuer_receiver_t

    f_receiver_t_scheduler_t_or_none_tuple = receiver_t.set_stopped(asyncio.CancelledError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == 0
    assert f_receiver_t_scheduler_t_or_none_tuple[1] is errorer_receiver_t


@pytest.mark.asyncio
async def test_set_error_skips_an_errorer_of_another_type() -> None:
    tail_receiver_t = receiver.T[int, int].of()
    receiver_t = errorer.T(a_type=KeyError, f=recover_key_error) + (
        errorer.T(a_type=Exception, f=recover) + tail_receiver_t
    )
    f_receiver_t_scheduler_t_or_none_tuple = receiver_t.set_error(ValueError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == -1
    assert f_receiver_t_scheduler_t_or_none_tuple[1] is tail_receiver_t

    f_receiver_t_scheduler_t_or_none_tuple = receiver_t.set_error(KeyError())
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    assert await f_receiver_t_scheduler_t_or_none_tuple[0]() == -2


def test_adding_a_stepper_leaves_the_receiver_unchanged() -> None:
    receiver_t = receiver.T[int, int].of()
    valuer_receiver_t = valuer.T(f=add_one) + receiver_t
    assert receiver_t.set_value(1) is None
    assert valuer_receiver_t.set_value(1) is not None


@pytest.mark.asyncio
async def test_empty_receiver_returns_the_senders_value() -> None:
    assert await (just.T()(1) | receiver.T[int, int].of()) == 1


@pytest.mark.asyncio
async def test_receiver_steppers_run_in_order() -> None:
    receiver_t = valuer.T(f=add_one) + (valuer.T(f=to_str) + (valuer.T(f=bracket) + receiver.T[str, str].of()))
    assert await (just.T()(1) | receiver_t) == '[<2>]'


@pytest.mark.asyncio
async def test_await_raises_a_receiver_stepper_exception() -> None:
    with pytest.raises(ValueError):
        await (just.T()(1) | valuer.T(f=fail) + (valuer.T(f=to_str) + receiver.T[str, str].of()))


@pytest.mark.asyncio
async def test_await_raises_cancelled_error_when_a_receiver_stepper_stops() -> None:
    with pytest.raises(asyncio.CancelledError):
        await (just.T()(1) | valuer.T(f=stop) + (valuer.T(f=to_str) + receiver.T[str, str].of()))


@pytest.mark.asyncio
async def test_errorer_recovers_from_an_earlier_stepper() -> None:
    receiver_t = valuer.T(f=fail) + (
        errorer.T(a_type=Exception, f=recover) + (valuer.T(f=to_str) + receiver.T[str, str].of())
    )
    assert await (just.T()(1) | receiver_t) == '<-1>'


@pytest.mark.asyncio
async def test_errorer_does_not_catch_a_later_stepper() -> None:
    receiver_t = errorer.T(a_type=Exception, f=recover) + (valuer.T(f=fail) + receiver.T[int, int].of())
    with pytest.raises(ValueError):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_errorer_catches_only_its_type() -> None:
    receiver_t = valuer.T(f=fail) + (
        errorer.T(a_type=KeyError, f=recover_key_error) + (
            errorer.T(a_type=Exception, f=recover) + receiver.T[int, int].of()
        )
    )
    assert await (just.T()(1) | receiver_t) == -1


@pytest.mark.asyncio
async def test_errorer_does_not_catch_a_stop() -> None:
    receiver_t = valuer.T(f=stop) + (errorer.T(a_type=Exception, f=recover) + receiver.T[int, int].of())
    with pytest.raises(asyncio.CancelledError):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_errorer_does_not_catch_a_base_exception() -> None:
    receiver_t = valuer.T(f=abort) + (errorer.T(a_type=Exception, f=recover) + receiver.T[int, int].of())
    with pytest.raises(Abort):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_stopper_recovers_from_an_earlier_stepper() -> None:
    receiver_t = valuer.T(f=stop) + (stopper.T(f=zero) + (valuer.T(f=to_str) + receiver.T[str, str].of()))
    assert await (just.T()(1) | receiver_t) == '<0>'


@pytest.mark.asyncio
async def test_stopper_runs_while_the_cancelled_error_is_handled() -> None:
    async def stop_with_message(i: int) -> int:
        raise asyncio.CancelledError(f'stopped at {i}')

    receiver_t = valuer.T(f=stop_with_message) + (
        valuer.T(f=to_str) + (stopper.T(f=describe) + receiver.T[str, str].of())
    )
    assert await (just.T()(1) | receiver_t) == 'stopped at 1'


@pytest.mark.asyncio
async def test_stopper_of_another_type_needs_a_receiver_of_the_union() -> None:
    receiver_t = stopper.T(f=describe) + (valuer.T(f=show) + receiver.T[str, str].of())
    typing.assert_type(receiver_t, receiver.T[int | str, str])
    assert await (just.T()(1) | (valuer.T(f=stop) + receiver_t)) == "''"
    assert await (just.T()(1) | (valuer.T(f=add_one) + receiver_t)) == '2'


@pytest.mark.asyncio
async def test_stopper_does_not_catch_an_exception() -> None:
    receiver_t = valuer.T(f=fail) + (stopper.T(f=zero) + receiver.T[int, int].of())
    with pytest.raises(ValueError):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_stopper_does_not_catch_a_base_exception() -> None:
    receiver_t = valuer.T(f=abort) + (stopper.T(f=zero) + receiver.T[int, int].of())
    with pytest.raises(Abort):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_stopper_does_not_catch_a_later_stepper() -> None:
    receiver_t = stopper.T(f=zero) + (valuer.T(f=stop) + receiver.T[int, int].of())
    with pytest.raises(asyncio.CancelledError):
        await (just.T()(1) | receiver_t)


@pytest.mark.asyncio
async def test_receiver_is_reusable() -> None:
    receiver_t = valuer.T(f=to_str) + receiver.T[str, str].of()
    assert [await (just.T()(i) | receiver_t) for i in range(3)] == ['<0>', '<1>', '<2>']


@pytest.mark.asyncio
async def test_await_runs_a_long_receiver_without_recursion() -> None:
    receiver_t: receiver.T[int, int] = receiver.T.of()
    for _ in range(100_000):
        receiver_t = valuer.T(f=add_one) + receiver_t
    assert await (just.T()(0) | receiver_t) == 100_000


def test_set_error_passes_many_errorers_of_another_type_without_recursion() -> None:
    receiver_t: receiver.T[int, int] = receiver.T.of()
    for _ in range(100_000):
        receiver_t = errorer.T(a_type=KeyError, f=recover_key_error) + receiver_t
    assert receiver_t.set_error(ValueError()) is None


def test_set_value_of_a_scheduled_receiver_returns_the_scheduler_and_the_receiver_after_it() -> None:
    tail_receiver_t = valuer.T(f=add_one) + receiver.T[int, int].of()
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.new_event_loop())
    f_receiver_t_scheduler_t_or_none_tuple = (scheduler_t + tail_receiver_t).set_value(1)
    scheduler_t.abstract_event_loop.close()
    assert f_receiver_t_scheduler_t_or_none_tuple is not None
    _, receiver_t, scheduler_t_or_none = f_receiver_t_scheduler_t_or_none_tuple
    assert receiver_t is tail_receiver_t
    assert scheduler_t_or_none is scheduler_t


def test_each_channel_reaches_a_scheduler_past_the_other_channels_steppers() -> None:
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.new_event_loop())
    scheduler_t.abstract_event_loop.close()
    tail_receiver_t = scheduler_t + receiver.T[int, int].of()
    valuer_receiver_t = valuer.T(f=add_one) + tail_receiver_t
    errorer_receiver_t = errorer.T(a_type=KeyError, f=recover) + tail_receiver_t
    stopper_receiver_t = stopper.T(f=zero) + tail_receiver_t
    for f_receiver_t_scheduler_t_or_none_tuple in (
        valuer_receiver_t.set_error(ValueError()),
        valuer_receiver_t.set_stopped(asyncio.CancelledError()),
        errorer_receiver_t.set_value(1),
        errorer_receiver_t.set_error(ValueError()),
        errorer_receiver_t.set_stopped(asyncio.CancelledError()),
        stopper_receiver_t.set_value(1),
        stopper_receiver_t.set_error(ValueError()),
    ):
        assert f_receiver_t_scheduler_t_or_none_tuple is not None
        assert f_receiver_t_scheduler_t_or_none_tuple[2] is scheduler_t


def test_a_stepper_before_a_scheduler_is_reached_first() -> None:
    scheduler_t = scheduler.T(abstract_event_loop=asyncio.new_event_loop())
    scheduler_t.abstract_event_loop.close()
    tail_receiver_t = scheduler_t + receiver.T[int, int].of()
    for f_receiver_t_scheduler_t_or_none_tuple in (
        (valuer.T(f=add_one) + tail_receiver_t).set_value(1),
        (errorer.T(a_type=Exception, f=recover) + tail_receiver_t).set_error(ValueError()),
        (stopper.T(f=zero) + tail_receiver_t).set_stopped(asyncio.CancelledError()),
    ):
        assert f_receiver_t_scheduler_t_or_none_tuple is not None
        assert f_receiver_t_scheduler_t_or_none_tuple[2] is None
