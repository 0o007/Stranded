import collections
import concurrent.futures
import contextlib
import dataclasses
import gc
import threading
import typing
import weakref

import pytest

from stranded.s import lru_cache


def get_future_by_key(composed: typing.Any) -> collections.OrderedDict[typing.Any, typing.Any]:
    caller_created = composed.caller_created_ts_tuple[0]
    assert isinstance(caller_created, lru_cache._LruCacheCallerCreated)
    return caller_created.future_by_key


def test_zero_args() -> None:
    call_count = 0

    @lru_cache.LruCache()
    def foo() -> None:
        nonlocal call_count
        call_count += 1

    foo()
    foo()
    assert call_count == 1


@pytest.mark.parametrize('arg', [None, 1, 'foo', 0.0])
def test_primitive_arg(arg: object) -> None:
    call_count = 0

    @lru_cache.LruCache()
    def foo(_: object) -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    assert foo(arg) == 1
    assert foo(arg) == 1
    assert call_count == 1


def test_arg_is_not_kept_alive() -> None:
    call_count = 0

    class Arg: ...

    @lru_cache.LruCache()
    def foo(_: object) -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    arg = Arg()
    arg_ref = weakref.ref(arg)
    assert foo(arg) == 1
    assert foo(arg) == 1
    assert call_count == 1
    assert len(get_future_by_key(foo)) == 1

    del arg
    gc.collect()
    assert arg_ref() is None
    assert len(get_future_by_key(foo)) == 0


def test_kwarg_is_not_kept_alive() -> None:

    class Arg: ...

    @lru_cache.LruCache()
    def foo(*, _: object) -> None: ...

    arg = Arg()
    arg_ref = weakref.ref(arg)
    foo(_=arg)
    assert len(get_future_by_key(foo)) == 1

    del arg
    gc.collect()
    assert arg_ref() is None
    assert len(get_future_by_key(foo)) == 0


def test_kwarg_order_shares_a_memo() -> None:
    call_count = 0

    @lru_cache.LruCache()
    def foo(*, a: int, b: int) -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    assert foo(a=0, b=1) == 1
    assert foo(b=1, a=0) == 1
    assert call_count == 1


def test_arg_that_has_no_weak_reference_is_memoized() -> None:
    call_count = 0

    @lru_cache.LruCache()
    def foo(_: object) -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    assert foo((1, 'foo')) == 1
    assert foo((1, 'foo')) == 1
    assert call_count == 1
    assert len(get_future_by_key(foo)) == 1


def test_equal_args_share_a_memo() -> None:
    call_count = 0

    @dataclasses.dataclass(frozen=True)
    class Arg:
        value: int

    @lru_cache.LruCache()
    def foo(_: object) -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    arg, equal_arg, unequal_arg = Arg(value=0), Arg(value=0), Arg(value=1)
    assert foo(arg) == 1
    assert foo(equal_arg) == 1
    assert foo(unequal_arg) == 2
    assert call_count == 2

    del arg
    gc.collect()
    assert foo(equal_arg) == 3


def test_unhashable_arg_raises() -> None:

    @lru_cache.LruCache()
    def foo(_: object) -> None: ...

    with pytest.raises(TypeError):
        foo([])


def test_method() -> None:
    call_count = 0

    class Foo:
        @lru_cache.LruCache()
        def foo(self) -> int:
            nonlocal call_count
            call_count += 1
            return call_count

    foo0, foo1 = Foo(), Foo()
    assert foo0.foo() == 1
    assert foo0.foo() == 1
    assert call_count == 1

    assert foo1.foo() == 2
    assert foo1.foo() == 2
    assert call_count == 2


def test_method_does_not_keep_its_instance_alive() -> None:

    class Arg: ...

    class Foo:
        @lru_cache.LruCache()
        def foo(self, _: object) -> None: ...

    foo, arg = Foo(), Arg()
    foo.foo(arg)
    foo_ref, arg_ref = weakref.ref(foo), weakref.ref(arg)

    del foo, arg
    gc.collect()
    assert foo_ref() is None
    assert arg_ref() is None


def test_classmethod() -> None:
    call_count = 0

    class Foo:
        @classmethod
        @lru_cache.LruCache()
        def foo(cls) -> None:
            nonlocal call_count
            call_count += 1

    foo0, foo1 = Foo(), Foo()
    foo0.foo()
    foo0.foo()
    assert call_count == 1

    foo1.foo()
    foo1.foo()
    assert call_count == 1

    Foo.foo()
    Foo.foo()
    assert call_count == 1


def test_size_expires_memos() -> None:
    call_count = 0

    class Foo:

        @lru_cache.LruCache(size=1)
        def foo(self, _: object) -> None:
            nonlocal call_count
            call_count += 1

    foo = Foo()
    foo.foo(0)
    foo.foo(1)
    foo.foo(0)
    assert call_count == 3


def test_size_method_is_per_instance() -> None:
    call_count = 0

    class Foo:

        @lru_cache.LruCache(size=1)
        def foo(self, _: object) -> None:
            nonlocal call_count
            call_count += 1

    class Bar(Foo):
        ...

    class Baz(Foo):
        ...

    (foo := Foo()).foo(0), (bar := Bar()).foo(0), (baz := Baz()).foo(0)
    assert call_count == 3
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 3
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 6
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 6
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 9
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 9
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 12
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 15


def test_size_classmethod_is_per_declaration() -> None:
    call_count = 0

    class Foo:

        @classmethod
        @lru_cache.LruCache(size=3)
        def foo(cls, _: object) -> None:
            nonlocal call_count
            call_count += 1

    class Bar(Foo):
        ...

    class Baz(Foo):
        ...

    (foo := Foo()).foo(0), (bar := Bar()).foo(0), (baz := Baz()).foo(0)
    assert call_count == 3
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 3
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 6
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 6
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 9
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 9
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 9
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 9


def test_size_staticmethod_is_per_declaration() -> None:
    call_count = 0

    class Foo:

        @staticmethod
        @lru_cache.LruCache(size=1)
        def foo(_: object) -> None:
            nonlocal call_count
            call_count += 1

    class Bar(Foo):
        ...

    class Baz(Foo):
        ...

    (foo := Foo()).foo(0), (bar := Bar()).foo(0), (baz := Baz()).foo(0)
    assert call_count == 1
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 1
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 2
    foo.foo(1), bar.foo(1), baz.foo(1)
    assert call_count == 2
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 3
    foo.foo(0), bar.foo(0), baz.foo(0)
    assert call_count == 3
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 3
    Foo().foo(0), Bar().foo(0), Baz().foo(0)
    assert call_count == 3


def test_herds_only_call_once() -> None:
    call_count = 0
    event = threading.Event()

    @lru_cache.LruCache()
    def foo() -> None:
        nonlocal call_count
        event.wait()
        call_count += 1

    threads = [threading.Thread(target=foo) for _ in range(10)]
    for thread in threads:
        thread.start()
    event.set()
    for thread in threads:
        thread.join()

    assert call_count == 1


def test_self_referential_return_annotation() -> None:

    @dataclasses.dataclass(eq=False)
    class Foo:
        @lru_cache.LruCache()
        def foo(self) -> Foo | None:
            return None

    assert Foo().foo() is None


def test_self_referential_return_annotation_classmethod() -> None:

    @dataclasses.dataclass
    class Foo:
        @classmethod
        @lru_cache.LruCache()
        def foo(cls) -> Foo | None:
            return None

    assert Foo.foo() is None


def test_exceptions_are_saved() -> None:
    call_count = 0

    class FooException(Exception):
        ...

    @lru_cache.LruCache()
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooException()

    with pytest.raises(FooException):
        foo()
    assert call_count == 1

    with pytest.raises(FooException):
        foo()
    assert call_count == 1


def test_base_exceptions_are_not_saved() -> None:
    call_count = 0

    class FooBaseException(BaseException):
        ...

    @lru_cache.LruCache()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise FooBaseException()
        return call_count

    with pytest.raises(FooBaseException):
        foo()
    assert len(get_future_by_key(foo)) == 0

    assert foo() == 2
    assert foo() == 2
    assert call_count == 2


def test_base_exception_cancels_waiters() -> None:
    call_count = 0
    entered = threading.Event()
    event = threading.Event()

    class FooBaseException(BaseException):
        ...

    @lru_cache.LruCache()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        entered.set()
        event.wait()
        if call_count == 1:
            raise FooBaseException()
        return call_count

    def call_foo() -> None:
        with contextlib.suppress(FooBaseException):
            foo()

    thread = threading.Thread(target=call_foo)
    thread.start()
    entered.wait()
    (future,) = get_future_by_key(foo).values()
    event.set()
    thread.join()

    assert future.cancelled()
    with pytest.raises(concurrent.futures.CancelledError):
        future.result()
    assert len(get_future_by_key(foo)) == 0

    assert foo() == 2
    assert foo() == 2
    assert call_count == 2
