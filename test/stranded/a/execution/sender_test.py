import asyncio
import typing

import pytest

from stranded.a import F, state
from stranded.a.execution import valuer, connector, errorer, just, receiver, sender, stopper, then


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


async def one() -> int:
    return 1


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def stopped(cancelled_error: asyncio.CancelledError) -> str:
    return 'stopped'


def append(suffix: str) -> F[[str], str]:
    async def f(s: str) -> str:
        return s + suffix

    return f


@pytest.mark.asyncio
async def test_await_returns_the_final_value() -> None:
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(add_one) | then.T()(to_str)) == '<2>'


@pytest.mark.asyncio
async def test_await_of_just_returns_its_value() -> None:
    assert await connector.T.of_sender_t(just.T()(1)) == 1


@pytest.mark.asyncio
async def test_await_of_a_sender_of_f_returns_its_value() -> None:
    assert await connector.T.of_sender_t(sender.T.of_f(one)) == 1


@pytest.mark.asyncio
async def test_await_raises_a_stepper_exception() -> None:
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(just.T()(1) | then.T()(fail) | then.T()(to_str))


@pytest.mark.asyncio
async def test_await_raises_the_exception_the_stepper_raised() -> None:
    value_error = ValueError()

    async def fail_with_value_error(i: int) -> int:
        raise value_error

    with pytest.raises(ValueError) as exception_info:
        await connector.T.of_sender_t(just.T()(1) | then.T()(fail_with_value_error))
    assert exception_info.value is value_error


@pytest.mark.asyncio
async def test_await_raises_cancelled_error_when_stopped() -> None:
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(just.T()(1) | then.T()(stop) | then.T()(to_str))


@pytest.mark.asyncio
async def test_connector_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(add_one) | then.T()(add_one))
    assert [await connector_t for _ in range(3)] == [3, 3, 3]


@pytest.mark.asyncio
async def test_sender_is_reusable() -> None:
    sender_t = just.T()(1) | then.T()(add_one)
    assert await connector.T.of_sender_t(sender_t | then.T()(add_one)) == 3
    assert await connector.T.of_sender_t(sender_t | then.T()(to_str)) == '<2>'
    assert await connector.T.of_sender_t(sender_t) == 2


@pytest.mark.asyncio
async def test_coordinators_compose_before_joining_a_sender() -> None:
    coordinator_t = then.T()(add_one) | then.T()(add_one)
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t | then.T()(to_str)) == '<3>'


@pytest.mark.asyncio
@pytest.mark.parametrize('left_grouped', [True, False])
async def test_steppers_run_in_order_across_sender_coordinator_and_receiver(left_grouped: bool) -> None:
    b, c, d = then.T()(append('b')), then.T()(append('c')), then.T()(append('d'))
    coordinator_t = (b | c) | d if left_grouped else b | (c | d)
    receiver_t = valuer.T(f=append('e')) + (
        valuer.T(f=append('f')) + (valuer.T(f=append('g')) + receiver.T[str, str].of())
    )
    sender_t = just.T()('') | then.T()(append('a')) | coordinator_t
    assert await (sender_t | receiver_t) == 'abcdefg'


@pytest.mark.asyncio
async def test_add_appends_a_valuer() -> None:
    sender_t = just.T()(1) + valuer.T(f=add_one) + valuer.T(f=to_str)
    assert await connector.T.of_sender_t(sender_t) == '<2>'


@pytest.mark.asyncio
async def test_add_appends_an_errorer() -> None:
    sender_t = just.T()(1) + valuer.T(f=fail) + errorer.T(a_type=Exception, f=recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_add_appends_a_stopper() -> None:
    sender_t = just.T()(1) + valuer.T(f=stop) + stopper.T(f=zero)
    assert await connector.T.of_sender_t(sender_t) == 0


@pytest.mark.asyncio
async def test_add_of_a_stopper_of_another_type_sends_the_union() -> None:
    stopped_sender_t = just.T()(1) + valuer.T(f=stop) + stopper.T(f=stopped)
    value_sender_t = just.T()(1) + valuer.T(f=add_one) + stopper.T(f=stopped)
    typing.assert_type(stopped_sender_t, sender.T[int | str, state.non_empty.T])
    assert await connector.T.of_sender_t(stopped_sender_t) == 'stopped'
    assert await connector.T.of_sender_t(value_sender_t) == 2


@pytest.mark.asyncio
async def test_add_leaves_the_sender_unchanged() -> None:
    sender_t = just.T()(1)
    add_one_sender_t = sender_t
    add_one_sender_t += valuer.T(f=add_one)
    assert await connector.T.of_sender_t(add_one_sender_t) == 2
    assert await connector.T.of_sender_t(sender_t) == 1


@pytest.mark.asyncio
async def test_await_runs_a_long_chain_without_recursion() -> None:
    sender_t: sender.T[int] = just.T()(0)
    for _ in range(100_000):
        sender_t = sender_t | then.T()(add_one)
    assert await connector.T.of_sender_t(sender_t | then.T()(to_str)) == '<100000>'


@pytest.mark.asyncio
async def test_await_of_a_sender_returns_the_final_value() -> None:
    assert await (just.T()(1) | then.T()(add_one) | then.T()(to_str)) == '<2>'


@pytest.mark.asyncio
async def test_await_of_a_sender_raises_a_stepper_exception() -> None:
    with pytest.raises(ValueError):
        await (just.T()(1) | then.T()(fail))


@pytest.mark.asyncio
async def test_await_of_a_sender_is_repeatable() -> None:
    sender_t = just.T()(1) | then.T()(add_one)
    assert await sender_t == 2
    assert await sender_t == 2
