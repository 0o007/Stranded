import concurrent.futures
import typing

import pytest

from stranded.s.execution import (
    connector,
    coordinator,
    just,
    just_error,
    just_stopped,
    let_value,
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


def twice(i: int) -> sender.T[int]:
    return just.T()(i * 2)


def twice_to_str(i: int) -> sender.T[str]:
    return just.T()(i * 2) | then.T()(to_str)


def error(i: int) -> sender.T[int]:
    return just_error.T()(ValueError(i))


def stopped(i: int) -> sender.T[int]:
    return just_stopped.T()()


def fail(i: int) -> sender.T[int]:
    raise ValueError(i)


def recovered(i: int) -> sender.T[int]:
    return just_error.T()(ValueError(i)) | upon_error.T()(recover)


def nested(i: int) -> sender.T[int]:
    return just.T()(i) | let_value.T()(twice) | then.T()(add_one)


def test_await_returns_the_value_of_the_sender_f_returns() -> None:
    assert connector.T.of_sender_t(just.T()(1) | let_value.T()(twice))() == 2


def test_the_steppers_of_the_sender_f_returns_run() -> None:
    sender_t = just.T()(1) | let_value.T()(twice_to_str)
    typing.assert_type(sender_t, sender.T[str])
    assert connector.T.of_sender_t(sender_t)() == '<2>'


def test_steppers_after_let_value_take_its_senders_value() -> None:
    assert connector.T.of_sender_t(just.T()(1) | let_value.T()(twice) | then.T()(to_str))() == '<2>'


def test_let_value_is_a_coordinator_of_fs_types() -> None:
    coordinator_t = let_value.T()(twice_to_str)
    typing.assert_type(coordinator_t, coordinator.T[int, str])
    assert connector.T.of_sender_t(just.T()(1) | coordinator_t)() == '<2>'


def test_let_value_runs_f_for_each_await() -> None:
    i_list: list[int] = []

    def record(i: int) -> sender.T[int]:
        i_list.append(i)
        return just.T()(i)

    sender_t = just.T()(1) | let_value.T()(record)
    assert connector.T.of_sender_t(sender_t)() == 1
    assert connector.T.of_sender_t(sender_t)() == 1
    assert i_list == [1, 1]


def test_await_raises_an_error_from_the_sender_f_returns() -> None:
    with pytest.raises(ValueError):
        connector.T.of_sender_t(just.T()(1) | let_value.T()(error))()


def test_await_raises_an_error_from_f() -> None:
    with pytest.raises(ValueError):
        connector.T.of_sender_t(just.T()(1) | let_value.T()(fail))()


def test_an_errorer_after_let_value_handles_an_error_from_its_sender() -> None:
    sender_t = just.T()(1) | let_value.T()(error) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_an_errorer_after_let_value_handles_an_error_from_f() -> None:
    sender_t = just.T()(1) | let_value.T()(fail) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_an_errorer_in_the_sender_f_returns_handles_its_error() -> None:
    assert connector.T.of_sender_t(just.T()(1) | let_value.T()(recovered) | then.T()(add_one))() == 0


def test_a_stopper_after_let_value_handles_a_stop_from_its_sender() -> None:
    sender_t = just.T()(1) | let_value.T()(stopped) | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_await_raises_cancelled_error_when_the_sender_f_returns_stops() -> None:
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(just.T()(1) | let_value.T()(stopped))()


def test_let_value_is_skipped_on_an_error() -> None:
    sender_t = just_error.T()(ValueError()) | let_value.T()(twice) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_let_value_nests() -> None:
    assert connector.T.of_sender_t(just.T()(1) | let_value.T()(nested))() == 3


def test_await_runs_many_let_values_in_a_row_without_recursion() -> None:
    sender_t = just.T()(1)
    for _ in range(10_000):
        sender_t = sender_t | let_value.T()(twice)
    assert connector.T.of_sender_t(sender_t | then.T()(recover))() == -1
