import concurrent.futures

import pytest

from stranded.s.execution import connector, just, then, upon_error


def add_one(i: int) -> int:
    return i + 1


def to_str(i: int) -> str:
    return f'<{i}>'


def fail(i: int) -> int:
    raise ValueError(i)


def stop(i: int) -> int:
    raise concurrent.futures.CancelledError


def recover(exception: Exception) -> int:
    return -1


def recover_again(exception: Exception) -> int:
    return -2


def describe(exception: Exception) -> str:
    return type(exception).__name__


def fail_to_recover(exception: Exception) -> int:
    raise KeyError


class Abort(BaseException):
    pass


def abort(i: int) -> int:
    raise Abort


def test_value_passes_through_when_nothing_raises() -> None:
    sender_t = just.T()(1) | then.T()(add_one) | upon_error.T()(recover) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<2>'


def test_recovers_from_an_upstream_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<-1>'


def test_handler_receives_the_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | then.T()(to_str) | upon_error.T()(describe)
    assert connector.T.of_sender_t(sender_t)() == 'ValueError'


def test_skips_the_steppers_between_the_exception_and_the_handler() -> None:
    sender_t = just.T()(1) | then.T()(fail) | then.T()(add_one) | then.T()(add_one) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_steppers_after_recovery_run() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(add_one) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<0>'


def test_only_the_first_handler_after_the_exception_runs() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(recover) | upon_error.T()(recover_again)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_does_not_catch_exceptions_after_it() -> None:
    sender_t = just.T()(1) | upon_error.T()(recover) | then.T()(fail)
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_does_not_catch_its_own_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(fail_to_recover)
    with pytest.raises(KeyError):
        connector.T.of_sender_t(sender_t)()


def test_a_later_handler_catches_an_earlier_handlers_exception() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_error.T()(fail_to_recover) | upon_error.T()(recover_again)
    assert connector.T.of_sender_t(sender_t)() == -2


def test_does_not_catch_cancelled_error() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_error.T()(recover)
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(sender_t)()


def test_does_not_catch_base_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(abort) | upon_error.T()(recover)
    with pytest.raises(Abort):
        connector.T.of_sender_t(sender_t)()


def test_composes_with_coordinators_before_joining_a_sender() -> None:
    coordinator_t = then.T()(fail) | upon_error.T()(recover) | then.T()(to_str)
    assert connector.T.of_sender_t(just.T()(1) | coordinator_t)() == '<-1>'


def test_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(fail) | upon_error.T()(recover) | then.T()(to_str))
    assert [connector_t() for _ in range(3)] == ['<-1>', '<-1>', '<-1>']


def test_recovers_after_a_long_chain_without_recursion() -> None:
    sender_t = just.T()(1) | then.T()(fail)
    for _ in range(100_000):
        sender_t = sender_t | then.T()(add_one)
    assert connector.T.of_sender_t(sender_t | upon_error.T()(recover))() == -1
