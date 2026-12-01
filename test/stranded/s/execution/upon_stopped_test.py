import concurrent.futures
import sys

import pytest

from stranded.s import F
from stranded.s.execution import connector, just, then, upon_error, upon_stopped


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


def zero() -> int:
    return 0


def ten() -> int:
    return 10


def stop_again() -> int:
    raise concurrent.futures.CancelledError


def fail_to_recover() -> int:
    raise KeyError


def describe() -> str:
    return str(sys.exception())


def reraise() -> int:
    raise


def stop_with_message(i: int) -> int:
    raise concurrent.futures.CancelledError(f'stopped at {i}')


class Abort(BaseException):
    pass


def abort(i: int) -> int:
    raise Abort


def wait(future: concurrent.futures.Future[None]) -> F[[int], int]:
    def f(i: int) -> int:
        future.result()
        return i

    return f


def test_value_passes_through_when_nothing_stops() -> None:
    sender_t = just.T()(1) | then.T()(add_one) | upon_stopped.T()(zero) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<2>'


def test_recovers_from_an_upstream_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<0>'


def test_handler_runs_while_the_cancelled_error_is_handled() -> None:
    sender_t = just.T()(1) | then.T()(stop_with_message) | then.T()(to_str) | upon_stopped.T()(describe)
    assert connector.T.of_sender_t(sender_t)() == 'stopped at 1'


def test_handler_re_raises_the_cancelled_error() -> None:
    sender_t = just.T()(1) | then.T()(stop_with_message) | upon_stopped.T()(reraise)
    with pytest.raises(concurrent.futures.CancelledError, match='stopped at 1'):
        connector.T.of_sender_t(sender_t)()


def test_a_later_handler_catches_a_re_raised_stop() -> None:
    sender_t = (
        just.T()(1) | then.T()(stop_with_message) | upon_stopped.T()(reraise) | then.T()(to_str)
        | upon_stopped.T()(describe)
    )
    assert connector.T.of_sender_t(sender_t)() == 'stopped at 1'


def test_skips_the_steppers_between_the_stop_and_the_handler() -> None:
    sender_t = just.T()(1) | then.T()(stop) | then.T()(add_one) | then.T()(add_one) | upon_stopped.T()(zero)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_steppers_after_recovery_run() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(add_one) | then.T()(to_str)
    assert connector.T.of_sender_t(sender_t)() == '<1>'


def test_only_the_first_handler_after_the_stop_runs() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | upon_stopped.T()(ten)
    assert connector.T.of_sender_t(sender_t)() == 0


def test_does_not_catch_stops_after_it() -> None:
    sender_t = just.T()(1) | upon_stopped.T()(zero) | then.T()(stop)
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(sender_t)()


def test_does_not_catch_its_own_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(stop_again)
    with pytest.raises(concurrent.futures.CancelledError):
        connector.T.of_sender_t(sender_t)()


def test_a_later_handler_catches_an_earlier_handlers_stop() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(stop_again) | upon_stopped.T()(ten)
    assert connector.T.of_sender_t(sender_t)() == 10


def test_does_not_catch_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(fail) | upon_stopped.T()(zero)
    with pytest.raises(ValueError):
        connector.T.of_sender_t(sender_t)()


def test_does_not_catch_base_exceptions() -> None:
    sender_t = just.T()(1) | then.T()(abort) | upon_stopped.T()(zero)
    with pytest.raises(Abort):
        connector.T.of_sender_t(sender_t)()


def test_handler_exception_reaches_a_later_upon_error() -> None:
    sender_t = just.T()(1) | then.T()(stop) | upon_stopped.T()(fail_to_recover) | upon_error.T()(recover)
    assert connector.T.of_sender_t(sender_t)() == -1


@pytest.mark.parametrize('upon_error_first', [True, False])
def test_stop_passes_upon_error_and_exception_passes_upon_stopped(upon_error_first: bool) -> None:
    coordinator_t = (
        upon_error.T()(recover) | upon_stopped.T()(zero)
        if upon_error_first
        else upon_stopped.T()(zero) | upon_error.T()(recover)
    )
    assert connector.T.of_sender_t(just.T()(1) | then.T()(stop) | coordinator_t)() == 0
    assert connector.T.of_sender_t(just.T()(1) | then.T()(fail) | coordinator_t)() == -1


def test_recovers_when_a_waited_future_is_cancelled() -> None:
    future: concurrent.futures.Future[None] = concurrent.futures.Future()
    sender_t = just.T()(1) | then.T()(wait(future)) | upon_stopped.T()(zero) | then.T()(to_str)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as thread_pool_executor:
        str_future = thread_pool_executor.submit(connector.T.of_sender_t(sender_t))
        future.cancel()
        assert str_future.result() == '<0>'


def test_cancelling_a_waited_future_stops_it_when_nothing_recovers() -> None:
    future: concurrent.futures.Future[None] = concurrent.futures.Future()
    sender_t = just.T()(1) | then.T()(wait(future)) | then.T()(to_str)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as thread_pool_executor:
        str_future = thread_pool_executor.submit(connector.T.of_sender_t(sender_t))
        future.cancel()
        with pytest.raises(concurrent.futures.CancelledError):
            str_future.result()


def test_is_reusable() -> None:
    connector_t = connector.T.of_sender_t(just.T()(1) | then.T()(stop) | upon_stopped.T()(zero) | then.T()(to_str))
    assert [connector_t() for _ in range(3)] == ['<0>', '<0>', '<0>']
