import pathlib
import tempfile
import typing

import pytest

from stranded.sqlite3.threading import Db


# TODO: Threaded tests are missing. This suite heavily relies upon determining whether coroutines are running vs
#  suspended (via a_single.eager_task_factory). Ideally, similar functionality exists for threading. Otherwise, we need
#  to find a_single way to determine that thread execution has reached a_single certain point. Ideally without mocking synchronization
#  primitives.


@pytest.fixture
def path() -> typing.Generator[pathlib.Path, None, None]:
    with tempfile.NamedTemporaryFile() as f:
        yield pathlib.Path(f.name)


def test_zero_args(path: pathlib.Path) -> None:
    call_count = 0

    @Db(path=path)
    def foo() -> None:
        nonlocal call_count
        call_count += 1

    foo()
    foo()
    assert call_count == 1


@pytest.mark.parametrize('arg', [None, 1, 'foo', 0.0])
def test_primitive_arg(path: pathlib.Path, arg: object) -> None:
    call_count = 0

    @Db(path=path)
    def foo(_: object) -> None:
        nonlocal call_count
        call_count += 1

    foo(arg)
    foo(arg)
    assert call_count == 1


def test_method(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:

        @Db(path=path)
        def foo(self) -> None:
            nonlocal call_count
            call_count += 1

    foo0, foo1 = Foo(), Foo()
    foo0.foo()
    foo0.foo()
    assert call_count == 1

    foo1.foo()
    foo1.foo()
    assert call_count == 2


def test_classmethod(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @classmethod
        @Db(path=path)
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


def test_staticmethod(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @staticmethod
        @Db(path=path)
        def foo() -> None:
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


@pytest.mark.parametrize('value', [
    # builtins.
    None,
    True,
    False,
    0,
    42,
    -7,
    3.14,
    1 + 2j,
    '',
    'foo',
    b'bytes',

    # containers.
    (),
    (1, 'two', 3.0),
    [],
    [1, 2, 3],
    {},
    {'a_single': 1, 'b': 2},
    {1, 2, 3},
    {'nums': [1, 2], 'pair': (3, 4), 'flag': True, 'inner': {'x': None}},
])
def test_round_trip(path: pathlib.Path, value: object) -> None:
    call_count = 0

    @Db(path=path)
    def foo() -> object:
        nonlocal call_count
        call_count += 1
        return value

    miss = foo()  # computed
    hit = foo()  # read back from the db

    assert miss == value and type(miss) is type(value)
    assert hit == value and type(hit) is type(value)
    assert call_count == 1
