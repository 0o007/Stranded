import concurrent.futures
import typing

import pytest

from stranded.s.execution import (
    connector,
    coordinator,
    just,
    just_error,
    just_stopped,
    let_error,
    sender,
    then,
    upon_error,
    upon_stopped,
)


def add_one(i: int) -> int:
    return i + 1


def to_str(i: int) -> str:
    return f'<{i}>'


def recover(exception: Exception) -> int:
    return -1


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def message(exception: Exception) -> sender.T[str]:
    return just.T()(str(exception))


def minus_one_to_str(exception: Exception) -> sender.T[str]:
    return just.T()(-1) | then.T()(to_str)


def error(exception: Exception) -> sender.T[int]:
    return just_error.T()(KeyError())


def stopped(exception: Exception) -> sender.T[int]:
    return just_stopped.T()()


def length(s: str) -> int:
    return len(s)


def fail(exception: Exception) -> sender.T[int]:
    raise KeyError


def test_await_returns_the_value_of_the_sender_f_returns() -> None:
    sender_t = just_error.T()(ValueError('x')) | let_error.T()(message)
    typing.assert_type(sender_t, sender.T[str])
    assert connector.T.of_sender_t(sender_t)() == 'x'


def test_the_steppers_of_the_sender_f_returns_run() -> None:
    assert connector.T.of_sender_t(just_error.T()(ValueError()) | let_error.T()(minus_one_to_str))() == '<-1>'


def test_let_error_is_skipped_on_a_value() -> None:
    sender_t = just.T()(1) | let_error.T()(message)
    typing.assert_type(sender_t, sender.T[int | str])
    assert connector.T.of_sender_t(sender_t)() == 1


def test_let_error_is_skipped_on_a_stop() -> None:
    sender_t = just_stopped.T()() | let_error.T()(message)
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(sender_t)()


def test_let_error_is_an_errorer_coordinator_of_fs_type() -> None:
    coordinator_t = let_error.T()(message)
    typing.assert_type(coordinator_t, coordinator.T[Exception, str])
    assert connector.T.of_sender_t(just_error.T()(ValueError('x')) | coordinator_t)() == 'x'


def test_steppers_after_let_error_take_its_senders_value() -> None:
    sender_t = just_error.T()(ValueError()) | let_error.T()(minus_one_to_str) | then.T()(length)
    assert connector.T.of_sender_t(sender_t)() == 4


def test_await_raises_an_error_from_the_sender_f_returns() -> None:
    with pytest.raises(KeyError):
        connector.T.of_sender_t(just_error.T()(ValueError()) | let_error.T()(error))()


def test_await_raises_an_error_from_f() -> None:
    with pytest.raises(KeyError):
        connector.T.of_sender_t(just_error.T()(ValueError()) | let_error.T()(fail))()


def test_an_errorer_after_let_error_handles_an_error_from_its_sender() -> None:
    sender_t = just_error.T()(ValueError()) | let_error.T()(error) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_a_stopper_after_let_error_handles_a_stop_from_its_sender() -> None:
    sender_t = just_error.T()(ValueError()) | let_error.T()(stopped) | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_let_error_handles_an_error_from_an_earlier_stepper() -> None:
    def fail_with(i: int) -> int:
        raise ValueError(i)

    sender_t = just.T()(1) | then.T()(fail_with) | let_error.T()(message)
    assert connector.T.of_sender_t(sender_t)() == '1'
