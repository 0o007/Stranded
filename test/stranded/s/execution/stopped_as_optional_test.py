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
    stopped_as_optional,
    then,
    upon_stopped,
)


def to_str(i: int) -> str:
    return f'<{i}>'


def stop(i: int) -> int:
    raise concurrent.futures.CancelledError


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def show(i_or_none: int | None) -> str:
    return repr(i_or_none)


def stop_or_none(i_or_none: int | None) -> int:
    raise concurrent.futures.CancelledError


def test_a_stop_becomes_none() -> None:
    sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()()
    typing.assert_type(sender_t, sender.T[int | None])
    assert connector.T.of_sender_t(sender_t)() is None


def test_a_value_passes_through() -> None:
    sender_t = just.T()(1) | stopped_as_optional.T()()
    typing.assert_type(sender_t, sender.T[int | None])
    assert connector.T.of_sender_t(sender_t)() == 1


def test_an_error_passes_through() -> None:
    sender_t = just_error.T()(ValueError()) | stopped_as_optional.T()()
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_just_stopped_becomes_a_sender_of_none() -> None:
    sender_t = just_stopped.T()() | stopped_as_optional.T()() | then.T()(show)
    assert connector.T.of_sender_t(sender_t)() == 'None'


def test_stopped_as_optional_is_a_stopper_coordinator_of_none() -> None:
    coordinator_t = stopped_as_optional.T()()
    typing.assert_type(coordinator_t, coordinator.T[concurrent.futures.CancelledError, None])


def test_the_next_stepper_takes_the_value_or_none() -> None:
    stopped_sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()() | then.T()(show)
    value_sender_t = just.T()(1) | stopped_as_optional.T()() | then.T()(show)
    assert connector.T.of_sender_t(stopped_sender_t)() == 'None'
    assert connector.T.of_sender_t(value_sender_t)() == '1'


def test_a_later_stopper_does_not_run() -> None:
    sender_t = just.T()(1) | then.T()(stop) | stopped_as_optional.T()() | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() is None


def test_a_stop_after_stopped_as_optional_is_not_caught() -> None:
    sender_t = just.T()(1) | stopped_as_optional.T()() | then.T()(stop_or_none)
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(sender_t)()
