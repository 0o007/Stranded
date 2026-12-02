import concurrent.futures
import typing

import pytest

from stranded.s.execution import (
    connector,
    just_error,
    sender,
    then,
    upon_error,
    upon_stopped,
)


def to_str(i: int) -> str:
    return f'<{i}>'


def message(exception: Exception) -> str:
    return str(exception)


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def test_await_raises_the_exception() -> None:
    value_error = ValueError('x')
    with pytest.raises(ValueError) as exception_info:
        connector.T.of_sender_t(just_error.T()(value_error))()
    assert exception_info.value is value_error


def test_an_errorer_handles_the_exception() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_error.T()(message)
    typing.assert_type(sender_t, sender.T[str])
    assert connector.T.of_sender_t(sender_t)() == 'x'


def test_a_valuer_after_just_error_is_skipped() -> None:
    sender_t = just_error.T()(ValueError('x')) | then.T()(to_str) | upon_error.T()(message)
    assert connector.T.of_sender_t(sender_t)() == 'x'


def test_a_stopper_does_not_handle_the_exception() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_stopped.T()(zero)
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_a_just_error_sender_is_reusable() -> None:
    sender_t = just_error.T()(ValueError('x')) | upon_error.T()(message)
    assert connector.T.of_sender_t(sender_t)() == 'x'
    assert connector.T.of_sender_t(sender_t)() == 'x'
