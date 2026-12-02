import concurrent.futures
import typing

import pytest

from stranded.s import F, state
from stranded.s.execution import valuer, connector, errorer, just, receiver, sender, stopper, then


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


def one() -> int:
    return 1


def zero(cancelled_error: concurrent.futures.CancelledError) -> int:
    return 0


def stopped(cancelled_error: concurrent.futures.CancelledError) -> str:
    return 'stopped'


def append(suffix: str) -> F[[str], str]:
    def f(s: str) -> str:
        return s + suffix

    return f


def test_call_returns_the_final_value() -> None:
    assert connector.T.of_sender_t(just.T()(1) | then.T()(add_one) | then.T()(to_str))() == '<2>'


def test_call_of_just_returns_its_value() -> None:
    assert connector.T.of_sender_t(just.T()(1))() == 1


def test_call_of_a_sender_of_f_returns_its_value() -> None:
    assert connector.T.of_sender_t(sender.T.of_f(one))() == 1


def test_call_raises_a_stepper_exception() -> None:
    with pytest.raises(ValueError):
        connector.T.of_sender_t(just.T()(1) | then.T()(fail) | then.T()(to_str))()


def test_call_raises_the_exception_the_stepper_raised() -> None:
    value_error = ValueError()

    def fail_with_value_error(i: int) -> int:
        raise value_error

    with pytest.raises(ValueError) as exception_info:
        connector.T.of_sender_t(just.T()(1) | then.T()(fail_with_value_error))()
    assert exception_info.value is value_error


def test_call_raises_cancelled_error_when_stopped() -> None:
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(just.T()(1) | then.T()(stop) | then.T()(to_str))()


def test_connector_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(add_one) | then.T()(add_one))
    assert [connector_t() for _ in range(3)] == [3, 3, 3]


def test_sender_is_reusable() -> None:
    sender_t = just.T()(1) | then.T()(add_one)
    assert connector.T.of_sender_t(sender_t | then.T()(add_one))() == 3
    assert connector.T.of_sender_t(sender_t | then.T()(to_str))() == '<2>'
    assert connector.T.of_sender_t(sender_t)() == 2


def test_coordinators_compose_before_joining_a_sender() -> None:
    coordinator_t = then.T()(add_one) | then.T()(add_one)
    assert connector.T.of_sender_t(just.T()(1) | coordinator_t | then.T()(to_str))() == '<3>'


@pytest.mark.parametrize('left_grouped', [True, False])
def test_steppers_run_in_order_across_sender_coordinator_and_receiver(left_grouped: bool) -> None:
    b, c, d = then.T()(append('b')), then.T()(append('c')), then.T()(append('d'))
    coordinator_t = (b | c) | d if left_grouped else b | (c | d)
    receiver_t = valuer.T(f=append('e')) + (
        valuer.T(f=append('f')) + (valuer.T(f=append('g')) + receiver.T[str, str].of())
    )
    sender_t = just.T()('') | then.T()(append('a')) | coordinator_t
    assert (sender_t | receiver_t)() == 'abcdefg'


def test_add_appends_a_valuer() -> None:
    sender_t = just.T()(1) + valuer.T(f=add_one) + valuer.T(f=to_str)
    assert connector.T.of_sender_t(sender_t)() == '<2>'


def test_add_appends_an_errorer() -> None:
    sender_t = just.T()(1) + valuer.T(f=fail) + errorer.T(a_type=Exception, f=recover)
    assert connector.T.of_sender_t(sender_t)() == -1


def test_add_appends_a_stopper() -> None:
    sender_t = just.T()(1) + valuer.T(f=stop) + stopper.T(f=zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_add_of_a_stopper_of_another_type_sends_the_union() -> None:
    stopped_sender_t = just.T()(1) + valuer.T(f=stop) + stopper.T(f=stopped)
    value_sender_t = just.T()(1) + valuer.T(f=add_one) + stopper.T(f=stopped)
    typing.assert_type(stopped_sender_t, sender.T[int | str, state.non_empty.T])
    assert connector.T.of_sender_t(stopped_sender_t)() == 'stopped'
    assert connector.T.of_sender_t(value_sender_t)() == 2


def test_add_leaves_the_sender_unchanged() -> None:
    sender_t = just.T()(1)
    add_one_sender_t = sender_t
    add_one_sender_t += valuer.T(f=add_one)
    assert connector.T.of_sender_t(add_one_sender_t)() == 2
    assert connector.T.of_sender_t(sender_t)() == 1


def test_call_runs_a_long_chain_without_recursion() -> None:
    sender_t: sender.T[int] = just.T()(0)
    for _ in range(100_000):
        sender_t = sender_t | then.T()(add_one)
    assert connector.T.of_sender_t(sender_t | then.T()(to_str))() == '<100000>'
