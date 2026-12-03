import asyncio
import typing

import pytest

from stranded.a import F
from stranded.a.execution import connector, coordinator, just, sender, then, upon_error, upon_stopped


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


async def recover_again(exception: Exception) -> int:
    return -2


async def describe(exception: Exception) -> str:
    return type(exception).__name__


async def show(int_or_str: int | str) -> str:
    return repr(int_or_str)


async def zero(cancelled_error: asyncio.CancelledError) -> int:
    return 0


async def fail_to_recover(exception: Exception) -> int:
    raise KeyError


class Abort(BaseException):
    pass


async def abort(i: int) -> int:
    raise Abort


def fail_before_awaiting() -> F[[int], int]:
    def f(i: int) -> typing.Coroutine[object, None, int]:
        raise ValueError(i)

    return f


@pytest.mark.asyncio
async def test_value_passes_through_when_nothing_raises() -> None:
    sender_t = just.T()(1) | then.T()(add_one) | upon_error.T()(recover) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<2>'


@pytest.mark.asyncio
async def test_recovers_from_an_upstream_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<-1>'


@pytest.mark.asyncio
async def test_recovers_from_an_exception_raised_before_awaiting() -> None:
    sender_t = just.T()(1) | then.T()(fail_before_awaiting()) | upon_error.T()(recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_handler_receives_the_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | then.T()(to_str) | upon_error.T()(describe)
    assert await connector.T.of_sender_t(sender_t) == 'ValueError'


@pytest.mark.asyncio
async def test_skips_the_steppers_between_the_exception_and_the_handler() -> None:
    sender_t = just.T()(1) | then.T()(fail) | then.T()(add_one) | then.T()(add_one) | upon_error.T()(recover)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_steppers_after_recovery_run() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(add_one) | then.T()(to_str)
    assert await connector.T.of_sender_t(sender_t) == '<0>'


@pytest.mark.asyncio
async def test_only_the_first_handler_after_the_exception_runs() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | upon_error.T()(recover_again)
    assert await connector.T.of_sender_t(sender_t) == -1


@pytest.mark.asyncio
async def test_does_not_catch_exceptions_after_it() -> None:
    sender_t = just.T()(1) | upon_error.T()(recover) | then.T()(fail)
    with pytest.raises(ValueError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_does_not_catch_its_own_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(fail_to_recover)
    with pytest.raises(KeyError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_a_later_handler_catches_an_earlier_handlers_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(fail_to_recover) | upon_error.T()(recover_again)
    assert await connector.T.of_sender_t(sender_t) == -2


@pytest.mark.asyncio
async def test_does_not_catch_cancelled_error() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_error.T()(recover)
    with pytest.raises(asyncio.CancelledError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_does_not_catch_base_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(abort) | upon_error.T()(recover)
    with pytest.raises(Abort):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_sends_the_union_of_the_value_and_the_handlers_result() -> None:
    failed_sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(describe)
    value_sender_t = just.T()(1) | then.T()(add_one) | upon_error.T()(describe)
    typing.assert_type(failed_sender_t, sender.T[int | str])
    assert await connector.T.of_sender_t(failed_sender_t) == 'ValueError'
    assert await connector.T.of_sender_t(value_sender_t) == 2


@pytest.mark.asyncio
async def test_the_next_step_takes_the_union() -> None:
    failed_sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(describe) | then.T()(show)
    value_sender_t = just.T()(1) | then.T()(add_one) | upon_error.T()(describe) | then.T()(show)
    assert await connector.T.of_sender_t(failed_sender_t) == "'ValueError'"
    assert await connector.T.of_sender_t(value_sender_t) == '2'


@pytest.mark.asyncio
async def test_handlers_compose_into_the_union_of_their_results() -> None:
    coordinator_t = upon_error.T()(fail_to_recover) | upon_error.T()(describe)
    typing.assert_type(coordinator_t, coordinator.T[Exception, int | str])
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail) | coordinator_t) == 'KeyError'


@pytest.mark.asyncio
async def test_composes_with_upon_stopped_into_the_union_of_their_results() -> None:
    coordinator_t = upon_error.T()(describe) | upon_stopped.T()(zero)
    typing.assert_type(coordinator_t, coordinator.T[Exception, str | int])
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail) | coordinator_t) == 'ValueError'
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(stop) | coordinator_t) == 0


@pytest.mark.asyncio
async def test_a_coordinator_after_a_handler_takes_the_handlers_type() -> None:
    coordinator_t = upon_error.T()(recover) | then.T()(to_str)
    typing.assert_type(coordinator_t, coordinator.T[int, str])
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail) | coordinator_t) == '<-1>'
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) == '<1>'


@pytest.mark.asyncio
async def test_a_handler_after_a_coordinator_adds_its_type() -> None:
    coordinator_t = then.T()(fail) | upon_error.T()(describe)
    typing.assert_type(coordinator_t, coordinator.T[int, int | str])
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) == 'ValueError'


@pytest.mark.asyncio
async def test_composes_with_coordinators_before_joining_a_sender() -> None:
    coordinator_t = then.T()(fail) | upon_error.T()(recover) | then.T()(to_str)
    assert await connector.T.of_sender_t(just.T()(1) | coordinator_t) == '<-1>'


@pytest.mark.asyncio
async def test_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(to_str))
    assert [await connector_t for _ in range(3)] == ['<-1>', '<-1>', '<-1>']


@pytest.mark.asyncio
async def test_recovers_after_a_long_chain_without_recursion() -> None:
    sender_t = just.T()(1) | then.T()(fail)
    for _ in range(100_000):
        sender_t = sender_t | then.T()(add_one)
    assert await connector.T.of_sender_t(sender_t | upon_error.T()(recover)) == -1


async def fail_with_value_error(i: int) -> int:
    raise ValueError(i)


async def fail_with_key_error(i: int) -> int:
    raise KeyError(i)


async def value_error_to_float(value_error: ValueError) -> float:
    return float(str(value_error))


async def lookup_error_name(lookup_error: LookupError) -> str:
    return type(lookup_error).__name__


@pytest.mark.asyncio
async def test_a_type_handles_an_exception_of_that_type() -> None:
    sender_t = just.T()(1) | then.T()(fail_with_value_error) | upon_error.T()(value_error_to_float, a_type=ValueError)
    typing.assert_type(sender_t, sender.T[int | float])
    assert await connector.T.of_sender_t(sender_t) == 1.0


@pytest.mark.asyncio
async def test_a_type_handles_an_exception_of_a_subtype() -> None:
    sender_t = just.T()(1) | then.T()(fail_with_key_error) | upon_error.T()(lookup_error_name, a_type=LookupError)
    assert await connector.T.of_sender_t(sender_t) == 'KeyError'


@pytest.mark.asyncio
async def test_a_type_does_not_handle_an_exception_of_another_type() -> None:
    sender_t = just.T()(1) | then.T()(fail_with_key_error) | upon_error.T()(value_error_to_float, a_type=ValueError)
    with pytest.raises(KeyError):
        await connector.T.of_sender_t(sender_t)


@pytest.mark.asyncio
async def test_an_exception_passes_a_handler_of_another_type_to_one_of_its_type() -> None:
    coordinator_t = upon_error.T()(value_error_to_float, a_type=ValueError) | upon_error.T()(
        lookup_error_name,
        a_type=LookupError,
    )
    typing.assert_type(coordinator_t, coordinator.T[Exception, float | str])
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail_with_key_error) | coordinator_t) == 'KeyError'
    assert await connector.T.of_sender_t(just.T()(1) | then.T()(fail_with_value_error) | coordinator_t) == 1.0


@pytest.mark.asyncio
async def test_a_handler_of_exception_takes_a_narrower_a_type() -> None:
    async def name(exception: Exception) -> str:
        return type(exception).__name__

    value_error_sender_t = just.T()(1) | then.T()(fail_with_value_error) | upon_error.T()(name, a_type=ValueError)
    key_error_sender_t = just.T()(1) | then.T()(fail_with_key_error) | upon_error.T()(name, a_type=ValueError)
    assert await connector.T.of_sender_t(value_error_sender_t) == 'ValueError'
    with pytest.raises(KeyError):
        await connector.T.of_sender_t(key_error_sender_t)
