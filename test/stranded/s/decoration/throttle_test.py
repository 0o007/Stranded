import concurrent.futures
import gc
import threading
import time
import typing
import weakref

import pytest

from stranded.s.decoration import subordinator, throttle


def get_state(f: object) -> throttle._SThrottleState:
    assert isinstance(f, subordinator.created.T)
    wrapper_created = f.wrapper_created_ts_tuple[0]
    assert isinstance(wrapper_created, throttle._SThrottleWrapperCreated)
    return wrapper_created.state


def wait_until(predicate: typing.Callable[[], bool]) -> None:
    deadline = time.monotonic() + 5
    while not predicate():
        assert time.monotonic() < deadline
        time.sleep(0.001)


def run_until[R](
    f: typing.Callable[[], R],
    n: int,
    predicate: typing.Callable[[], bool],
    event: threading.Event,
) -> list[concurrent.futures.Future[R]]:
    with concurrent.futures.ThreadPoolExecutor(max_workers=n) as thread_pool_executor:
        futures = [thread_pool_executor.submit(f) for _ in range(n)]
        try:
            wait_until(predicate)
        finally:
            event.set()
    return futures


def test_throttle_additive_increase_adds_1() -> None:
    event = threading.Event()
    lock = threading.Lock()
    n_running = 0

    @throttle.T()
    def foo() -> None:
        nonlocal n_running
        with lock:
            n_running += 1
        event.wait()
        with lock:
            n_running -= 1

    state = get_state(foo)
    for i in range(1, 10):
        event.clear()
        for future in run_until(foo, i + 1, lambda: n_running == i and state.num_waiting == 1, event):
            future.result()


def test_max_running_caps_concurrency() -> None:
    event = threading.Event()
    lock = threading.Lock()
    n_running = 0

    @throttle.T(max_running=2)
    def foo() -> None:
        nonlocal n_running
        with lock:
            n_running += 1
        event.wait()
        with lock:
            n_running -= 1

    state = get_state(foo)
    for _ in range(5):
        event.clear()
        for future in run_until(foo, 4, lambda: state.num_running + state.num_waiting == 4, event):
            future.result()
        assert state.cap_running <= 2

    event.clear()
    for future in run_until(foo, 4, lambda: n_running == 2 and state.num_waiting == 2, event):
        future.result()


def test_exception_does_not_deadlock() -> None:
    call_count = 0

    class FooException(Exception): ...

    @throttle.T()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise FooException()
        return call_count

    with pytest.raises(FooException):
        foo()

    assert get_state(foo).num_running == 0
    assert foo() == 2


def test_exceptions_shrink_cap() -> None:
    event = threading.Event()
    lock = threading.Lock()
    n_running = 0

    class FooException(Exception): ...

    def foo(fail: bool) -> None:
        nonlocal n_running
        with lock:
            n_running += 1
        event.wait()
        with lock:
            n_running -= 1
        if fail:
            raise FooException()

    @throttle.T()
    def throttled_foo(fail: bool) -> None:
        foo(fail)

    def succeeding_foo() -> None:
        throttled_foo(False)

    def failing_foo() -> None:
        throttled_foo(True)

    state = get_state(throttled_foo)
    for i in range(1, 4):
        event.clear()
        for future in run_until(succeeding_foo, i + 1, lambda: state.num_running + state.num_waiting == i + 1, event):
            future.result()

    event.clear()
    futures = run_until(failing_foo, 4, lambda: n_running == 4, event)
    assert all(isinstance(future.exception(), FooException) for future in futures)

    event.clear()
    for future in run_until(succeeding_foo, 4, lambda: n_running == 1 and state.num_waiting == 3, event):
        future.result()


def test_max_waiting_rejects() -> None:
    event = threading.Event()

    @throttle.T(max_waiting=1)
    def foo() -> None:
        event.wait()

    def rejected() -> bool:
        with pytest.raises(throttle.SThrottleException):
            foo()
        return True

    state = get_state(foo)
    for future in run_until(foo, 2, lambda: state.num_running == 1 and state.num_waiting == 1 and rejected(), event):
        future.result()


def test_base_exception_frees_its_place() -> None:
    call_count = 0

    class FooBaseException(BaseException): ...

    @throttle.T()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise FooBaseException()
        return call_count

    with pytest.raises(FooBaseException):
        foo()

    assert get_state(foo).num_running == 0
    assert foo() == 2


def test_method_is_per_instance() -> None:
    event = threading.Event()
    lock = threading.Lock()
    n_running = 0

    class Foo:
        @throttle.T()
        def foo(self) -> None:
            nonlocal n_running
            with lock:
                n_running += 1
            event.wait()
            with lock:
                n_running -= 1

    def foo() -> None:
        Foo().foo()

    for future in run_until(foo, 3, lambda: n_running == 3, event):
        future.result()


def test_method_does_not_keep_its_instance_alive() -> None:

    class Foo:
        @throttle.T()
        def foo(self) -> None: ...

    foo = Foo()
    foo.foo()
    foo_ref = weakref.ref(foo)

    del foo
    gc.collect()
    assert foo_ref() is None
