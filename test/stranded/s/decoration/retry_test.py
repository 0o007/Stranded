import pytest

from stranded.s.decoration import retry


def test_one_retry() -> None:
    call_count = 0

    @retry.T(n=1)
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise Exception()

    with pytest.raises(Exception):
        foo()

    assert call_count == 2


def test_zero_retries() -> None:
    call_count = 0

    class FooException(Exception): ...

    @retry.T(n=0)
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooException()

    with pytest.raises(FooException):
        foo()

    assert call_count == 1


def test_returns_after_failures() -> None:
    call_count = 0

    @retry.T()
    def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count < 5:
            raise ValueError(call_count)
        return call_count

    assert foo() == 5
    assert call_count == 5


def test_retries_reset_per_call() -> None:
    call_count = 0

    @retry.T(n=1)
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise ValueError()

    for _ in range(3):
        with pytest.raises(ValueError):
            foo()

    assert call_count == 6


def test_base_exceptions_are_not_retried() -> None:
    call_count = 0

    class FooBaseException(BaseException): ...

    @retry.T()
    def foo() -> None:
        nonlocal call_count
        call_count += 1
        raise FooBaseException()

    with pytest.raises(FooBaseException):
        foo()

    assert call_count == 1


def test_method() -> None:
    call_count = 0

    class Foo:
        @retry.T(n=2)
        def foo(self, x: int) -> int:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError()
            return x

    assert Foo().foo(7) == 7
    assert call_count == 3
