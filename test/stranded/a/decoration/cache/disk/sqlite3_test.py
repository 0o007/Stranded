import pathlib
import tempfile
import typing

import pytest

from stranded.a.decoration.cache.disk import sqlite3


@pytest.fixture
def path() -> typing.Generator[pathlib.Path, None, None]:
    with tempfile.NamedTemporaryFile() as f:
        yield pathlib.Path(f.name)


@pytest.mark.asyncio
async def test_zero_args(path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=path)
    async def foo() -> None:
        nonlocal call_count
        call_count += 1

    await foo()
    await foo()
    assert call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('arg', [None, 1, 'foo', 0.0])
async def test_primitive_arg(path: pathlib.Path, arg: object) -> None:
    call_count = 0

    @sqlite3.T(path=path)
    async def foo(_: object) -> None:
        nonlocal call_count
        call_count += 1

    await foo(arg)
    await foo(arg)
    assert call_count == 1


@pytest.mark.asyncio
async def test_returns_memoized_value(path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=path)
    async def foo(bar: int) -> dict[str, int]:
        nonlocal call_count
        call_count += 1
        return {'bar': bar, 'call_count': call_count}

    assert await foo(1) == {'bar': 1, 'call_count': 1}
    assert await foo(1) == {'bar': 1, 'call_count': 1}
    assert await foo(2) == {'bar': 2, 'call_count': 2}


@pytest.mark.asyncio
async def test_persists_across_decorations(path: pathlib.Path) -> None:
    call_count = 0

    async def foo(bar: int) -> int:
        nonlocal call_count
        call_count += 1
        return bar

    assert await sqlite3.T(path=path)(foo)(1) == 1
    assert await sqlite3.T(path=path)(foo)(1) == 1
    assert call_count == 1

    assert await sqlite3.T(path=path, version='0.0.1')(foo)(1) == 1
    assert call_count == 2


@pytest.mark.asyncio
async def test_keyword_only_args_are_part_of_the_key(path: pathlib.Path) -> None:

    @sqlite3.T(path=path)
    async def foo(*, bar: int) -> int:
        return bar

    assert await foo(bar=1) == 1
    assert await foo(bar=2) == 2


@pytest.mark.asyncio
async def test_defaults_share_a_memo(path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=path)
    async def foo(bar: int = 1) -> None:
        nonlocal call_count
        call_count += 1

    await foo()
    await foo(1)
    await foo(bar=1)
    assert call_count == 1


@pytest.mark.asyncio
async def test_exceptions_are_not_memoized(path: pathlib.Path) -> None:
    call_count = 0

    @sqlite3.T(path=path)
    async def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise ValueError()

    for _ in range(2):
        with pytest.raises(ValueError):
            await foo()
    assert call_count == 2


@pytest.mark.asyncio
async def test_method(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:

        @sqlite3.T(path=path)
        async def foo(self) -> None:
            nonlocal call_count
            call_count += 1

    foo0, foo1 = Foo(), Foo()
    await foo0.foo()
    await foo0.foo()
    assert call_count == 1

    await foo1.foo()
    await foo1.foo()
    assert call_count == 2


@pytest.mark.asyncio
async def test_classmethod(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @classmethod
        @sqlite3.T(path=path)
        async def foo(cls) -> None:
            nonlocal call_count
            call_count += 1

    foo0, foo1 = Foo(), Foo()
    await foo0.foo()
    await foo0.foo()
    assert call_count == 1

    await foo1.foo()
    await foo1.foo()
    assert call_count == 1

    await Foo.foo()
    await Foo.foo()
    assert call_count == 1


@pytest.mark.asyncio
async def test_staticmethod(path: pathlib.Path) -> None:
    call_count = 0

    class Foo:
        @staticmethod
        @sqlite3.T(path=path)
        async def foo() -> None:
            nonlocal call_count
            call_count += 1

    foo0, foo1 = Foo(), Foo()
    await foo0.foo()
    await foo0.foo()
    assert call_count == 1

    await foo1.foo()
    await foo1.foo()
    assert call_count == 1

    await Foo.foo()
    await Foo.foo()
    assert call_count == 1
