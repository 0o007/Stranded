import pytest

from stranded.a.decoration import retry


@pytest.mark.asyncio
async def test_one_retry() -> None:
    call_count = 0

    @retry.T(n=1)
    async def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise Exception()

    with pytest.raises(Exception):
        await foo()

    assert call_count == 2


@pytest.mark.asyncio
async def test_zero_retries() -> None:
    call_count = 0

    class FooException(Exception): ...

    @retry.T(n=0)
    async def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooException()

    with pytest.raises(FooException):
        await foo()

    assert call_count == 1


@pytest.mark.asyncio
async def test_returns_after_failures() -> None:
    call_count = 0

    @retry.T()
    async def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count < 5:
            raise ValueError(call_count)
        return call_count

    assert await foo() == 5
    assert call_count == 5


@pytest.mark.asyncio
async def test_retries_reset_per_call() -> None:
    call_count = 0

    @retry.T(n=1)
    async def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise ValueError()

    for _ in range(3):
        with pytest.raises(ValueError):
            await foo()

    assert call_count == 6


@pytest.mark.asyncio
async def test_base_exceptions_are_not_retried() -> None:
    call_count = 0

    class FooBaseException(BaseException): ...

    @retry.T()
    async def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooBaseException()

    with pytest.raises(FooBaseException):
        await foo()

    assert call_count == 1


@pytest.mark.asyncio
async def test_method() -> None:
    call_count = 0

    class Foo:
        @retry.T(n=2)
        async def foo(self, x: int) -> int:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError()
            return x

    assert await Foo().foo(7) == 7
    assert call_count == 3
