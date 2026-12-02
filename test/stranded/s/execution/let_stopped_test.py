import concurrent.futures
import sys
import typing

import pytest

from stranded.s.execution import (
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


def to_str(i: int) -> str:
    return f'<{i}>'


def recover(exception: Exception) -> int:
    return -1


def ten(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 10


def zero(cancelled_error: concurrent.futures.CancelledError) -> sender.T[int]:
    return just.T()(0)


def zero_to_str(cancelled_error: concurrent.futures.CancelledError) -> sender.T[str]:
    return just.T()(0) | then.T()(to_str)


def handled(cancelled_error: concurrent.futures.CancelledError) -> sender.T[bool]:
    return just.T()(sys.exception() is cancelled_error)


def error(cancelled_error: concurrent.futures.CancelledError) -> sender.T[int]:
    return just_error.T()(KeyError())


def stopped(cancelled_error: concurrent.futures.CancelledError) -> sender.T[int]:
    return just_stopped.T()()


def fail(cancelled_error: concurrent.futures.CancelledError) -> sender.T[int]:
    raise KeyError


def reraise(cancelled_error: concurrent.futures.CancelledError) -> sender.T[int]:
    raise


def test_await_returns_the_value_of_the_sender_f_returns() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(zero)
    typing.assert_type(sender_t, sender.T[int])
    assert connector.T.of_sender_t(sender_t)() == 0


def test_the_steppers_of_the_sender_f_returns_run() -> None:
    assert connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(zero_to_str))() == '<0>'


def test_f_runs_while_the_cancelled_error_is_handled() -> None:
    assert connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(handled))() is True


def test_let_stopped_is_skipped_on_a_value() -> None:
    sender_t = just.T()('a') | let_stopped.T()(zero)
    typing.assert_type(sender_t, sender.T[str | int])
    assert connector.T.of_sender_t(sender_t)() == 'a'


def test_let_stopped_is_skipped_on_an_error() -> None:
    sender_t = just_error.T()(ValueError()) | let_stopped.T()(zero)
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_let_stopped_is_a_stopper_coordinator_of_fs_type() -> None:
    coordinator_t = let_stopped.T()(zero_to_str)
    typing.assert_type(coordinator_t, coordinator.T[concurrent.futures.CancelledError, str])
    assert connector.T.of_sender_t(just_stopped.T()() | coordinator_t)() == '<0>'


def test_steppers_after_let_stopped_take_its_senders_value() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(zero) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<0>'


def test_await_raises_an_error_from_the_sender_f_returns() -> None:
    with pytest.raises(KeyError):
        connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(error))()


def test_await_raises_an_error_from_f() -> None:
    with pytest.raises(KeyError):
        connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(fail))()


def test_f_can_re_raise_the_cancelled_error() -> None:
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(just_stopped.T()() | let_stopped.T()(reraise))()


def test_an_errorer_after_let_stopped_handles_an_error_from_its_sender() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(error) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_a_stopper_after_let_stopped_handles_a_stop_from_its_sender() -> None:
    sender_t = just_stopped.T()() | let_stopped.T()(stopped) | upon_stopped.T()(ten)
    assert connector.T.of_sender_t(sender_t)() == 10
