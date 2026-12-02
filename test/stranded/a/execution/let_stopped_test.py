import asyncio
import sys
import typing

import pytest

from stranded.a.execution import (
    connector,
    coordinator,
    just,
    just_error,
    just_stopped,
    let_stopped,
    sender,
    then,
    upon_error,
    upon_stopped,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def recover(exception: Exception) -> int:
    return -1


async def ten(cancelled_error: asyncio.CancelledError) -> int:
    return 10


async def zero(cancelled_error: asyncio.CancelledError) -> sender.T[int]:
    return just.T()(0)


async def zero_to_str(cancelled_error: asyncio.CancelledError) -> sender.T[str]:
    return just.T()(0) | then.T()(to_str)


async def handled(cancelled_error: asyncio.CancelledError) -> sender.T[bool]:
    return just.T()(sys.exception() is cancelled_error)


async def error(cancelled_error: asyncio.CancelledError) -> sender.T[int]:
    return just_error.T()(KeyError())


async def stopped(cancelled_error: asyncio.CancelledError) -> sender.T[int]:
    return just_stopped.T()()


async def fail(cancelled_error: asyncio.CancelledError) -> sender.T[int]:
    raise KeyError


async def reraise(cancelled_error: asyncio.CancelledError) -> sender.T[int]:
    raise


@pytest.mark.asyncio
async def test_await_returns_the_value_of_the_sender_f_returns() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(zero)
    typing.assert_type(sender_t, sender.T[int])
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_the_steppers_of_the_sender_f_returns_run() -> None:
    assert await connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(zero_to_str)) == '<0>'


@pytest.mark.asyncio
async def test_f_runs_while_the_cancelled_error_is_handled() -> None:
    assert await connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(handled)) is True


@pytest.mark.asyncio
async def test_let_stopped_is_skipped_on_a_value() -> None:
    sender_t = just.T()('a') | let_stopped.T()(zero)
    typing.assert_type(sender_t, sender.T[str | int])
    assert await connector.T.of_sender_t(sender_t) == 'a'


@pytest.mark.asyncio
async def test_let_stopped_is_skipped_on_an_error() -> None:
    sender_t = just_error.T()(ValueError()) | let_stopped.T()(zero)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_let_stopped_is_a_stopper_coordinator_of_fs_type() -> None:
    coordinator_t = let_stopped.T()(zero_to_str)
    typing.assert_type(coordinator_t, coordinator.T[asyncio.CancelledError, str])
    assert await connector.T.of_sender_t(just_stopped.T()() | coordinator_t) == '<0>'


@pytest.mark.asyncio
async def test_steppers_after_let_stopped_take_its_senders_value() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(zero) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<0>'


@pytest.mark.asyncio
async def test_await_raises_an_error_from_the_sender_f_returns() -> None:
    with pytest.raises(KeyError):
        await connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(error))


@pytest.mark.asyncio
async def test_await_raises_an_error_from_f() -> None:
    with pytest.raises(KeyError):
        await connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(fail))


@pytest.mark.asyncio
async def test_f_can_re_raise_the_cancelled_error() -> None:
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(reraise))


@pytest.mark.asyncio
async def test_an_errorer_after_let_stopped_handles_an_error_from_its_sender() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(error) | upon_error.T()(recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_a_stopper_after_let_stopped_handles_a_stop_from_its_sender() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(stopped) | upon_stopped.T()(ten)
    assert await connector.T.of_sender_t(sender_t) == 10
