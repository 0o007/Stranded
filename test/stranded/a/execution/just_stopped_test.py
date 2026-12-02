import asyncio
import sys
import typing

import pytest

from stranded.a.execution import (
    connector,
    just_stopped,
    sender,
    then,
    upon_error,
    upon_stopped,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def recover(exception: Exception) -> int:
    return -1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def handled(cancelled_error: asyncio.CancelledError) -> bool:
    return sys.exception() is cancelled_error


@pytest.mark.asyncio
async def test_await_raises_cancelled_error() -> None:
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(just_stopped.T()())


@pytest.mark.asyncio
async def test_a_stopper_handles_the_stop() -> None:
    sender_t = just_stopped.T()() | upon_stopped.T()(zero)
    typing.assert_type(sender_t, sender.T[int])
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_a_stopper_runs_while_the_cancelled_error_is_handled() -> None:
    assert await connector.T.of_sender_t(just_stopped.T()() | upon_stopped.T()(handled)) is True


@pytest.mark.asyncio
async def test_a_valuer_after_just_stopped_is_skipped() -> None:
    sender_t = just_stopped.T()() | then.T()(to_str) | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_an_errorer_does_not_handle_the_stop() -> None:
    sender_t = just_stopped.T()() | upon_error.T()(recover)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_a_just_stopped_sender_is_reusable() -> None:
    sender_t = just_stopped.T()() | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) == 0
    assert await connector.T.of_sender_t(sender_t) == 0
