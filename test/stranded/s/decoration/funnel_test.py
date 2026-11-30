import concurrent.futures
import dataclasses
import gc
import threading
import typing
import weakref

import pytest

from stranded.s.decoration import funnel


@dataclasses.dataclass(eq=False, kw_only=True, slots=True)
class Key:
    herd_size: int
    value: int = 0
    herded: threading.Event = dataclasses.field(default_factory=threading.Event)
    idents: set[int] = dataclasses.field(default_factory=set)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Key) and other.value == self.value

    def __hash__(self) -> int:
        self.idents.add(threading.get_ident())
        if self.herd_size <= len(self.idents):
            self.herded.set()
        return hash(self.value)


def run_herds[R](
    f_key_tuples: list[tuple[typing.Callable[[Key], R], Key]],
    event: threading.Event,
) -> list[concurrent.futures.Future[R]]:
    max_workers = sum(key.herd_size for _, key in f_key_tuples)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as thread_pool_executor:
        futures = [
            thread_pool_executor.submit(f, key)
            for f, key in f_key_tuples
            for _ in range(key.herd_size)
        ]
        try:
            for _, key in f_key_tuples:
                assert key.herded.wait(timeout=5)
        finally:
            event.set()
    return futures


def test_does_not_memoize() -> None:
    call_count = 0

    @funnel.T()
    def foo() -> None:
        nonlocal call_count
        call_count += 1

    foo()
    foo()
    assert call_count == 2


def test_herds_only_call_once() -> None:
    call_count = 0
    event = threading.Event()

    @funnel.T()
    def foo(_: Key) -> None:
        nonlocal call_count
        event.wait()
        call_count += 1

    for future in run_herds([(foo, Key(herd_size=10))], event):
        future.result()

    assert call_count == 1


def test_separate_calls_do_not_coalesce_after_completion() -> None:
    call_count = 0
    event = threading.Event()

    @funnel.T()
    def foo(_: Key) -> None:
        nonlocal call_count
        event.wait()
        call_count += 1

    for future in run_herds([(foo, Key(herd_size=5))], event):
        future.result()
    assert call_count == 1

    event.clear()
    for future in run_herds([(foo, Key(herd_size=5))], event):
        future.result()
    assert call_count == 2


def test_different_keys_do_not_coalesce() -> None:
    call_count = 0
    event = threading.Event()
    lock = threading.Lock()

    @funnel.T()
    def foo(_: Key) -> None:
        nonlocal call_count
        event.wait()
        with lock:
            call_count += 1

    for future in run_herds([(foo, Key(herd_size=5, value=0)), (foo, Key(herd_size=5, value=1))], event):
        future.result()

    assert call_count == 2


def test_return_value_is_shared_with_herd() -> None:
    call_count = 0
    event = threading.Event()

    @funnel.T()
    def foo(_: Key) -> int:
        nonlocal call_count
        event.wait()
        call_count += 1
        return call_count

    results = [future.result() for future in run_herds([(foo, Key(herd_size=5))], event)]

    assert call_count == 1
    assert results == [1, 1, 1, 1, 1]


def test_method() -> None:
    call_count = 0
    event = threading.Event()
    lock = threading.Lock()

    class Foo:
        @funnel.T()
        def foo(self, _: Key) -> int:
            nonlocal call_count
            event.wait()
            with lock:
                call_count += 1
                return call_count

    foo0, foo1 = Foo(), Foo()
    for future in run_herds([(foo0.foo, Key(herd_size=2)), (foo1.foo, Key(herd_size=2))], event):
        future.result()

    assert call_count == 2


def test_exceptions_propagate_to_herd() -> None:
    call_count = 0
    event = threading.Event()

    class FooException(Exception): ...

    @funnel.T()
    def foo(_: Key) -> None:
        nonlocal call_count
        event.wait()
        call_count += 1
        raise FooException()

    futures = run_herds([(foo, Key(herd_size=5))], event)

    assert call_count == 1
    assert all(isinstance(future.exception(), FooException) for future in futures)


def test_exceptions_are_not_memoized() -> None:
    call_count = 0

    class FooException(Exception): ...

    @funnel.T()
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooException()

    with pytest.raises(FooException):
        foo()
    assert call_count == 1

    with pytest.raises(FooException):
        foo()
    assert call_count == 2


def test_method_does_not_keep_its_instance_alive() -> None:

    class Foo:
        @funnel.T()
        def foo(self) -> None: ...

    foo = Foo()
    foo.foo()
    foo_ref = weakref.ref(foo)

    del foo
    gc.collect()
    assert foo_ref() is None


def test_base_exception_cancels_herd() -> None:
    call_count = 0
    event = threading.Event()

    class FooBaseException(BaseException): ...

    @funnel.T()
    def foo(_: Key) -> None:
        nonlocal call_count
        event.wait()
        call_count += 1
        raise FooBaseException()

    base_exceptions = [future.exception() for future in run_herds([(foo, Key(herd_size=5))], event)]

    assert call_count == 1
    assert sum(isinstance(base_exception, FooBaseException) for base_exception in base_exceptions) == 1
    assert sum(
        isinstance(base_exception, concurrent.futures.CancelledError) for base_exception in base_exceptions
    ) == 4


def test_base_exception_does_not_block_later_calls() -> None:
    call_count = 0

    class FooBaseException(BaseException): ...

    @funnel.T()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise FooBaseException()
        return call_count

    with pytest.raises(FooBaseException):
        foo()

    assert foo() == 2
