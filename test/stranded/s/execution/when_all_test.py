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
    when_all,
)


def to_str(i: int) -> str:
    return f'<{i}>'


def recover(exception: Exception) -> int:
    return -1


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def total(is_tuple: tuple[int, ...]) -> int:
    return sum(is_tuple)


def test_call_returns_each_senders_value_in_order() -> None:
    sender_t = when_all.T()(just.T()(1), just.T()('a'), just.T()(1) | then.T()(to_str))
    typing.assert_type(sender_t, sender.T[tuple[int, str, str]])
    assert connector.T.of_sender_t(sender_t)() == (1, 'a', '<1>')


def test_call_of_no_senders_returns_an_empty_tuple() -> None:
    sender_t = when_all.T()()
    typing.assert_type(sender_t, sender.T[tuple[()]])
    assert connector.T.of_sender_t(sender_t)() == ()


def test_each_count_of_senders_keeps_each_type() -> None:
    typing.assert_type(when_all.T()(just.T()(1)), sender.T[tuple[int]])
    typing.assert_type(when_all.T()(just.T()(1), just.T()('a')), sender.T[tuple[int, str]])
    typing.assert_type(
        when_all.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a')),
        sender.T[tuple[int, str, float, bytes]],
    )
    sender_t = when_all.T()(just.T()(1), just.T()('a'), just.T()(1.0), just.T()(b'a'), just.T()(None))
    typing.assert_type(sender_t, sender.T[tuple[int, str, float, bytes, None]])
    assert connector.T.of_sender_t(sender_t)() == (1, 'a', 1.0, b'a', None)


def test_many_senders_of_one_type_give_a_tuple_of_any_length() -> None:
    sender_t = when_all.T()(*(just.T()(i) for i in range(10)))
    typing.assert_type(sender_t, sender.T[tuple[int, ...]])
    assert connector.T.of_sender_t(sender_t)() == tuple(range(10))


def test_steppers_after_when_all_take_the_tuple() -> None:
    sender_t = when_all.T()(*(just.T()(i) for i in range(4))) | then.T()(total)
    assert connector.T.of_sender_t(sender_t)() == 6


def test_call_raises_the_first_error_and_runs_no_later_sender() -> None:
    i_list: list[int] = []

    def record(i: int) -> int:
        i_list.append(i)
        return i

    sender_t = when_all.T()(
        just.T()(1) | then.T()(record),
        just_error.T()(ValueError()),
        just.T()(3) | then.T()(record),
    )
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()
    assert i_list == [1]


def test_call_raises_the_cancelled_error_of_a_stopped_sender() -> None:
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(when_all.T()(just.T()(1), just_stopped.T()()))()


def test_an_errorer_after_when_all_handles_the_error_of_a_sender() -> None:
    sender_t = when_all.T()(just.T()(1), just_error.T()(ValueError())) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_a_stopper_after_when_all_handles_the_stop_of_a_sender() -> None:
    sender_t = when_all.T()(just.T()(1), just_stopped.T()()) | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_a_sender_that_recovers_does_not_stop_the_others() -> None:
    sender_t = when_all.T()(just.T()(1), just_error.T()(ValueError()) | upon_error.T()(recover))
    assert connector.T.of_sender_t(sender_t)() == (1, -1)


def test_a_when_all_sender_is_reusable() -> None:
    sender_t = when_all.T()(just.T()(1), just.T()('a'))
    assert connector.T.of_sender_t(sender_t)() == (1, 'a')
    assert connector.T.of_sender_t(sender_t)() == (1, 'a')
