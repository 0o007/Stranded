import concurrent.futures
import typing

import pytest

from stranded.s.execution import (
    connector,
    just,
    just_error,
    just_stopped,
    sender,
    then,
    upon_error,
    upon_stopped,
    when_any,
)


def to_str(i: int) -> str:
    return f'<{i}>'


def recover(exception: Exception) -> int:
    return -1


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def test_call_returns_the_value_of_the_first_sender_and_runs_no_later_sender() -> None:
    i_list: list[int] = []

    def record(i: int) -> int:
        i_list.append(i)
        return i

    sender_t = when_any.T()(just.T()(1) | then.T()(record), just.T()(2) | then.T()(record))
    assert connector.T.of_sender_t(sender_t)() == 1
    assert i_list == [1]


def test_senders_of_other_types_give_a_sender_of_their_union() -> None:
    sender_t = when_any.T()(just.T()(1), just.T()(2) | then.T()(to_str))
    typing.assert_type(sender_t, sender.T[int | str])
    assert connector.T.of_sender_t(sender_t)() == 1


def test_each_count_of_senders_keeps_each_type() -> None:
    typing.assert_type(when_any.T()(just.T()(1)), sender.T[int])
    typing.assert_type(when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0)), sender.T[int | str | float])
    typing.assert_type(
        when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a')),
        sender.T[int | str | float | bytes],
    )
    sender_t = when_any.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a'), just.T()(None))
    typing.assert_type(sender_t, sender.T[int | str | float | bytes | None])
    assert connector.T.of_sender_t(sender_t)() == 1


def test_many_senders_of_one_type_give_a_sender_of_that_type() -> None:
    sender_t = when_any.T()(just.T()(0), *(just.T()(i) for i in range(1, 10)))
    typing.assert_type(sender_t, sender.T[int])
    assert connector.T.of_sender_t(sender_t)() == 0


def test_call_raises_the_error_of_the_first_sender() -> None:
    with pytest.raises(ValueError):
        connector.T.of_sender_t(when_any.T()(just_error.T()(ValueError()), just.T()(1)))()


def test_an_errorer_after_when_any_handles_the_error() -> None:
    sender_t = when_any.T()(just_error.T()(ValueError()), just.T()(1)) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_a_sender_that_stops_passes_to_the_next_sender() -> None:
    assert connector.T.of_sender_t(when_any.T()(just_stopped.T()(), just.T()(2)))() == 2


def test_call_raises_the_first_cancelled_error_when_every_sender_stops() -> None:
    cancelled_error = concurrent.futures.CancelledError()

    def stop(i: int) -> int:
        raise cancelled_error

    sender_t = when_any.T()(just.T()(1) | then.T()(stop), just_stopped.T()())
    with pytest.raises(concurrent.futures.CancelledError) as exception_info:
        connector.T.of_sender_t(sender_t)()
    assert exception_info.value is cancelled_error


def test_a_stopper_after_when_any_handles_every_sender_stopping() -> None:
    sender_t = when_any.T()(just_stopped.T()(), just_stopped.T()()) | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_a_when_any_sender_is_reusable() -> None:
    sender_t = when_any.T()(just_stopped.T()(), just.T()(2))
    assert connector.T.of_sender_t(sender_t)() == 2
    assert connector.T.of_sender_t(sender_t)() == 2
