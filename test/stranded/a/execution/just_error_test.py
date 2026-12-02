import asyncio
import typing

import pytest

from stranded.a.execution import (
    connector,
    just_error,
    sender,
    then,
    upon_error,
    upon_stopped,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def message(exception: Exception) -> str:
    return str(exception)


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


@pytest.mark.asyncio
async def test_await_raises_the_exception() -> None:
    value_error = ValueError('x')
    with pytest.raises(ValueError) as exception_info:
        await connector.T.of_sender_t(just_error.T()(value_error))
    assert exception_info.value is value_error


@pytest.mark.asyncio
async def test_an_errorer_handles_the_exception() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_error.T()(message)
    typing.assert_type(sender_t, sender.T[str])
    assert await connector.T.of_sender_t(sender_t) == 'x'


@pytest.mark.asyncio
async def test_a_valuer_after_just_error_is_skipped() -> None:
    sender_t = just_error.T()(ValueError('x')) | then.T()(to_str) | upon_error.T()(message)
    assert await connector.T.of_sender_t(sender_t) == 'x'


@pytest.mark.asyncio
async def test_a_stopper_does_not_handle_the_exception() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_stopped.T()(zero)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_a_just_error_sender_is_reusable() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_error.T()(message)
    assert await connector.T.of_sender_t(sender_t) == 'x'
    assert await connector.T.of_sender_t(sender_t) == 'x'
