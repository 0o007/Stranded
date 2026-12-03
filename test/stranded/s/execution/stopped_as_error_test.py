import concurrent.futures
import typing

import pytest

from stranded.s.execution import (
    connector,
    coordinator,
    just,
    just_error,
    just_stopped,
    sender,
    stopped_as_error,
    then,
    upon_error,
    upon_stopped,
)


def to_str(i: int) -> str:
    return f'<{i}>'


def stop(i: int) -> int:
    raise concurrent.futures.CancelledError


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def message(exception: Exception) -> str:
    return str(exception)


def context(exception: Exception) -> bool:
    return isinstance(exception.__context__, concurrent.futures.CancelledError)


def test_a_stop_becomes_the_exception() -> None:
    value_error = ValueError('x')
    sender_t = just.T()(1) | then.T()(stop) | stopped_as_error.T()(value_error)
    typing.assert_type(sender_t, sender.T[int])
    with pytest.raises(ValueError) as exception_info:
        connector.T.of_sender_t(sender_t)()
    assert exception_info.value is value_error


def test_a_value_passes_through() -> None:
    sender_t = just.T()(1) | stopped_as_error.T()(ValueError('x'))
    assert connector.T.of_sender_t(sender_t)() == 1


def test_an_error_passes_through() -> None:
    sender_t = just_error.T()(KeyError()) | stopped_as_error.T()(ValueError('x'))
    with pytest.raises(KeyError):
        connector.T.of_sender_t(sender_t)()


def test_a_later_errorer_handles_the_exception() -> None:
    sender_t = just_stopped.T()() | stopped_as_error.T()(ValueError('x')) | upon_error.T()(message)
    typing.assert_type(sender_t, sender.T[str])
    assert connector.T.of_sender_t(sender_t)() == 'x'


def test_an_earlier_errorer_does_not_handle_the_exception() -> None:
    sender_t = just_stopped.T()() | upon_error.T()(message) | stopped_as_error.T()(ValueError('x'))
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_a_later_stopper_does_not_run() -> None:
    sender_t = just_stopped.T()() | stopped_as_error.T()(ValueError('x')) | upon_stopped.T()(zero)
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_the_exception_is_raised_while_the_cancelled_error_is_handled() -> None:
    sender_t = just_stopped.T()() | stopped_as_error.T()(ValueError('x')) | upon_error.T()(context)
    assert connector.T.of_sender_t(sender_t)() is True


def test_stopped_as_error_is_a_stopper_coordinator_of_never() -> None:
    coordinator_t = stopped_as_error.T()(ValueError('x'))
    typing.assert_type(coordinator_t, coordinator.T[concurrent.futures.CancelledError, typing.Never])


def test_the_next_stepper_takes_the_senders_type() -> None:
    sender_t = just.T()(1) | stopped_as_error.T()(ValueError('x')) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<1>'
