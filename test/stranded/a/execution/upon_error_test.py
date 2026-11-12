import asyncio

import pytest

from stranded.a.execution import just, receiver, then, upon_error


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


async def describe(exception: Exception) -> str:
    return type(exception).__name__


async def identity(s: str) -> str:
    return s


@pytest.mark.asyncio
async def test_value_passes_through_when_nothing_raises() -> None:
    sender_created_t = just.T()(1) | then.T()(add_one) | upon_error.T()(recover)
    assert await (sender_created_t | receiver.creating.T().to_created_t(f=to_str)) == '<2>'


@pytest.mark.asyncio
async def test_recovers_from_an_upstream_exception() -> None:
    sender_created_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover)
    assert await (sender_created_t | receiver.creating.T().to_created_t(f=to_str)) == '<-1>'


@pytest.mark.asyncio
async def test_handler_receives_the_exception() -> None:
    sender_created_t = just.T()(1) | then.T()(fail) | then.T()(to_str) | upon_error.T()(describe)
    assert await (sender_created_t | receiver.creating.T().to_created_t(f=identity)) == 'ValueError'


@pytest.mark.asyncio
async def test_steps_after_recovery_run() -> None:
    sender_created_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(add_one)
    assert await (sender_created_t | receiver.creating.T().to_created_t(f=to_str)) == '<0>'


@pytest.mark.asyncio
async def test_does_not_catch_exceptions_after_it() -> None:
    sender_created_t = just.T()(1) | upon_error.T()(recover) | then.T()(fail)
    with pytest.raises(ValueError):
        await (sender_created_t | receiver.creating.T().to_created_t(f=to_str))


@pytest.mark.asyncio
async def test_does_not_catch_cancelled_error() -> None:
    sender_created_t = just.T()(1) | then.T()(stop) | upon_error.T()(recover)
    with pytest.raises(asyncio.CancelledError):
        await (sender_created_t | receiver.creating.T().to_created_t(f=to_str))


@pytest.mark.asyncio
async def test_is_reusable() -> None:
    connector_created_t = (
        just.T()(1) | then.T()(fail) | upon_error.T()(recover) | receiver.creating.T().to_created_t(f=to_str)
    )
    assert [await connector_created_t for _ in range(3)] == ['<-1>', '<-1>', '<-1>']

