import asyncio

import pytest

from stranded.a import F
from stranded.a.execution import just, receiver, sender, then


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


def append(suffix: str) -> F[[str], str]:
    async def f(s: str) -> str:
        return s + suffix

    return f


@pytest.mark.asyncio
async def test_await_returns_the_final_value() -> None:
    assert await (just.T()(1) | then.T()(add_one) | receiver.creating.T().to_created_t(f=to_str)) == '<2>'


@pytest.mark.asyncio
async def test_await_of_just_returns_its_value() -> None:
    assert await (just.T()(1) | receiver.creating.T().to_created_t(f=add_one)) == 2


@pytest.mark.asyncio
async def test_receiver_steps_run_in_order() -> None:
    receiver_created_t = receiver.creating.T().to_created_t(f=bracket).with_f(to_str).with_f(add_one)
    assert await (just.T()(1) | receiver_created_t) == '[<2>]'


@pytest.mark.asyncio
async def test_await_raises_a_step_exception() -> None:
    with pytest.raises(ValueError):
        await (just.T()(1) | then.T()(fail) | receiver.creating.T().to_created_t(f=to_str))


@pytest.mark.asyncio
async def test_await_raises_a_receiver_step_exception() -> None:
    with pytest.raises(ValueError):
        await (just.T()(1) | receiver.creating.T().to_created_t(f=to_str).with_f(fail))


@pytest.mark.asyncio
async def test_await_raises_cancelled_error_when_stopped() -> None:
    with pytest.raises(asyncio.CancelledError):
        await (just.T()(1) | then.T()(stop) | receiver.creating.T().to_created_t(f=to_str))


@pytest.mark.asyncio
async def test_connector_is_reusable() -> None:
    connector_created_t = just.T()(1) | then.T()(add_one) | receiver.creating.T().to_created_t(f=add_one)
    assert [await connector_created_t for _ in range(3)] == [3, 3, 3]


@pytest.mark.asyncio
async def test_receiver_is_reusable() -> None:
    receiver_created_t = receiver.creating.T().to_created_t(f=to_str)
    assert [await (just.T()(i) | receiver_created_t) for i in range(3)] == ['<0>', '<1>', '<2>']


@pytest.mark.asyncio
async def test_coordinators_compose_before_joining_a_sender() -> None:
    coordinator_created_t = then.T()(add_one) | then.T()(add_one)
    assert await (just.T()(1) | coordinator_created_t | receiver.creating.T().to_created_t(f=to_str)) == '<3>'


@pytest.mark.asyncio
@pytest.mark.parametrize('left_grouped', [True, False])
async def test_steps_run_in_order_across_sender_coordinator_and_receiver(left_grouped: bool) -> None:
    b, c, d = then.T()(append('b')), then.T()(append('c')), then.T()(append('d'))
    coordinator_created_t = (b | c) | d if left_grouped else b | (c | d)
    receiver_created_t = receiver.creating.T().to_created_t(f=append('g')).with_f(append('f')).with_f(append('e'))
    sender_created_t = just.T()('') | then.T()(append('a')) | coordinator_created_t
    assert await (sender_created_t | receiver_created_t) == 'abcdefg'


@pytest.mark.asyncio
async def test_await_runs_a_long_chain_without_recursion() -> None:
    sender_created_t: sender.created.T[int] = just.T()(0)
    for _ in range(100_000):
        sender_created_t = sender_created_t | then.T()(add_one)
    assert await (sender_created_t | receiver.creating.T().to_created_t(f=to_str)) == '<100000>'


@pytest.mark.asyncio
async def test_await_runs_a_long_receiver_without_recursion() -> None:
    receiver_created_t: receiver.created.T[int, str] = receiver.creating.T().to_created_t(f=to_str)
    for _ in range(100_000):
        receiver_created_t = receiver_created_t.with_f(add_one)
    assert await (just.T()(0) | receiver_created_t) == '<100000>'
