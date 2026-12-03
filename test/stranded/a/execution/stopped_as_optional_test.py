import asyncio
import typing

import pytest

from stranded.a.execution import (
    connector,
    coordinator,
    just,
    just_error,
    just_stopped,
    sender,
    stopped_as_optional,
    then,
    upon_stopped,
)


async def to_str(i: int) -> str:
    return f'<{i}>'


async def stop(i: int) -> int:
    raise asyncio.CancelledError


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def show(i_or_none: int | None) -> str:
    return repr(i_or_none)


async def stop_or_none(i_or_none: int | None) -> int:
    raise asyncio.CancelledError


@pytest.mark.asyncio
async def test_a_stop_becomes_none() -> None:
    sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()()
    typing.assert_type(sender_t, sender.T[int | None])
    assert await connector.T.of_sender_t(sender_t) is None


@pytest.mark.asyncio
async def test_a_value_passes_through() -> None:
    sender_t = just.T()(1) | stopped_as_optional.T()()
    typing.assert_type(sender_t, sender.T[int | None])
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_an_error_passes_through() -> None:
    sender_t = just_error.T()(ValueError()) | stopped_as_optional.T()()
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_just_stopped_becomes_a_sender_of_none() -> None:
    sender_t = just_stopped.T()() | stopped_as_optional.T()() | then.T()(show)
    assert await connector.T.of_sender_t(sender_t) == 'None'


@pytest.mark.asyncio
async def test_stopped_as_optional_is_a_stopper_coordinator_of_none() -> None:
    coordinator_t = stopped_as_optional.T()()
    typing.assert_type(coordinator_t, coordinator.T[asyncio.CancelledError, None])


@pytest.mark.asyncio
async def test_the_next_stepper_takes_the_value_or_none() -> None:
    stopped_sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()() | then.T()(show)
    value_sender_t = just.T()(1) | stopped_as_optional.T()() | then.T()(show)
    assert await connector.T.of_sender_t(stopped_sender_t) == 'None'
    assert await connector.T.of_sender_t(value_sender_t) == '1'


@pytest.mark.asyncio
async def test_a_later_stopper_does_not_run() -> None:
    sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()() | upon_stopped.T()(zero)
    assert await connector.T.of_sender_t(sender_t) is None


@pytest.mark.asyncio
async def test_a_stop_after_stopped_as_optional_is_not_caught() -> None:
    sender_t = just.T()(1) | stopped_as_optional.T()() | then.T()(stop_or_none)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)
