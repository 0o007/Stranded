import pathlib

import pytest

from stranded.s.decoration.cache.disk import sqlite3


def test_zero_args(tmp_path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=tmp_path / 'db')
    def foo() -> None:
        nonlocal call_count
        call_count += 1

    foo()
    foo()
    assert call_count == 1


@pytest.mark.parametrize('arg', [None, 1, 'foo', 0.0])
def test_primitive_arg(tmp_path: pathlib.Path, arg: object) -> None:
    call_count = 0

    @sqlite3.T(path=tmp_path / 'db')
    def foo(_: object) -> None:
        nonlocal call_count
        call_count += 1

    foo(arg)
    foo(arg)
    assert call_count == 1


def test_returns_memoized_value(tmp_path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=tmp_path / 'db')
    def foo(bar: int) -> dict[str, int]:
        nonlocal call_count
        call_count += 1
        return {'bar': bar, 'call_count': call_count}

    assert foo(1) == {'bar': 1, 'call_count': 1}
    assert foo(1) == {'bar': 1, 'call_count': 1}
    assert foo(2) == {'bar': 2, 'call_count': 2}


def test_persists_across_decorations(tmp_path: pathlib.Path) -> None:
    call_count = 0

    def foo(bar: int) -> int:
        nonlocal call_count
        call_count += 1
        return bar

    assert sqlite3.T(path=tmp_path / 'db')(foo)(1) == 1
    assert sqlite3.T(path=tmp_path / 'db')(foo)(1) == 1
    assert call_count == 1

    assert sqlite3.T(path=tmp_path / 'db', version='0.0.1')(foo)(1) == 1
    assert call_count == 2


def test_keyword_only_args_are_part_of_the_key(tmp_path: pathlib.Path) -> None:

    @sqlite3.T(path=tmp_path / 'db')
    def foo(*, bar: int) -> int:
        return bar

    assert foo(bar=1) == 1
    assert foo(bar=2) == 2


def test_defaults_share_a_memo(tmp_path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=tmp_path / 'db')
    def foo(bar: int = 1) -> None:
        nonlocal call_count
        call_count += 1

    foo()
    foo(1)
    foo(bar=1)
    assert call_count == 1


def test_exceptions_are_not_memoized(tmp_path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=tmp_path / 'db')
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise ValueError()

    for _ in range(2):
        with pytest.raises(ValueError):
            foo()
    assert call_count == 2


def test_method(tmp_path: pathlib.Path) -> None:
    call_count = 0

    class Foo:

        @sqlite3.T(path=tmp_path / 'db')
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


def test_classmethod(tmp_path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @classmethod
        @sqlite3.T(path=tmp_path / 'db')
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


def test_staticmethod(tmp_path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @staticmethod
        @sqlite3.T(path=tmp_path / 'db')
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
