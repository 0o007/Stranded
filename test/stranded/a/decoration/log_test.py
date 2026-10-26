import dataclasses
import logging

import pytest

from stranded.a.decoration import log
from stranded.a.decoration.cache.memory import lru


@pytest.mark.asyncio
async def test_zero_args(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    @log.T()
    async def foo(bar: int) -> int:
        return 42

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo(777)

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert return_record.levelname == 'INFO'


@pytest.mark.asyncio
async def test_return_none_logs_at_warning_by_default(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    @log.T()
    async def foo() -> int | None:
        return None

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo()

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert return_record.levelname == 'WARNING'


@pytest.mark.asyncio
async def test_return_value_logs_at_info_by_default(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    @log.T()
    async def foo() -> int | None:
        return 42

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo()

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert return_record.levelname == 'INFO'


@pytest.mark.asyncio
async def test_exception_logs_at_error_by_default(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    class FooException(Exception): ...

    @log.T()
    async def foo(bar: int) -> None:
        raise FooException(bar)

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        with pytest.raises(FooException):
            await foo(7)

    call_record, exception_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert exception_record.levelname == 'ERROR'
    assert exception_record.getMessage().endswith('!! 7')


@pytest.mark.asyncio
async def test_levels_are_configurable(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    @log.T(call_level=lambda: 'INFO', return_level=lambda r: 'CRITICAL')
    async def foo() -> int:
        return 42

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo()

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'INFO'
    assert return_record.levelname == 'CRITICAL'


@pytest.mark.asyncio
async def test_returns_value() -> None:

    @log.T()
    async def foo(bar: int) -> int:
        return bar + 1

    assert await foo(41) == 42


@pytest.mark.asyncio
async def test_composes_with_lru() -> None:
    calls = 0

    @lru.T()
    @log.T()
    async def foo(bar: int) -> int:
        nonlocal calls
        calls += 1
        return bar + 1

    assert await foo(41) == 42
    assert await foo(41) == 42
    assert calls == 1


@pytest.mark.asyncio
async def test_method_logs_arguments_without_self(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    class Foo:
        @log.T()
        async def foo(self, bar: int) -> int:
            return bar

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await Foo().foo(3)

    _, return_record = log_capture_fixture.records
    assert return_record.getMessage() == "(bar: int) -> int :: {'bar': 3} -> 3"


@pytest.mark.asyncio
async def test_self_referential_return_none_logs_at_warning(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    @dataclasses.dataclass
    class Foo:
        @log.T()
        async def foo(self) -> Foo | None:
            return None

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await Foo().foo()

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert return_record.levelname == 'WARNING'


@pytest.mark.asyncio
async def test_self_referential_return_none_logs_at_warning_classmethod(
    log_capture_fixture: pytest.LogCaptureFixture,
) -> None:

    @dataclasses.dataclass
    class Foo:
        @classmethod
        @log.T()
        async def foo(cls) -> Foo | None:
            return None

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await Foo.foo()

    call_record, return_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert return_record.levelname == 'WARNING'


@pytest.mark.asyncio
async def test_call_level_receives_arguments(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    def call_level(bar: int, *, baz: str) -> log.T.Level:
        return 'WARNING' if bar < 0 or not baz else 'DEBUG'

    @log.T(call_level=call_level)
    async def foo(bar: int, *, baz: str) -> None: ...

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo(1, baz='baz')
        await foo(-1, baz='baz')
        await foo(1, baz='')

    assert [record.levelname for record in log_capture_fixture.records[::2]] == ['DEBUG', 'WARNING', 'WARNING']


@pytest.mark.asyncio
async def test_return_level_receives_return_value(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    def return_level(r: int) -> log.T.Level:
        return 'CRITICAL' if r < 0 else 'INFO'

    @log.T(return_level=return_level)
    async def foo(bar: int) -> int:
        return bar

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        await foo(1)
        await foo(-1)

    assert [record.levelname for record in log_capture_fixture.records[1::2]] == ['INFO', 'CRITICAL']


@pytest.mark.asyncio
async def test_except_level_receives_exception(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    def except_level(base_exception: BaseException) -> log.T.Level:
        return 'WARNING' if isinstance(base_exception, KeyError) else 'CRITICAL'

    @log.T(except_level=except_level)
    async def foo(bar: int) -> None:
        raise KeyError(bar) if bar else ValueError(bar)

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        with pytest.raises(KeyError):
            await foo(1)
        with pytest.raises(ValueError):
            await foo(0)

    assert [record.levelname for record in log_capture_fixture.records[1::2]] == ['WARNING', 'CRITICAL']


@pytest.mark.asyncio
async def test_base_exception_logs_at_debug_by_default(log_capture_fixture: pytest.LogCaptureFixture) -> None:

    class FooBaseException(BaseException): ...

    @log.T()
    async def foo() -> None:
        raise FooBaseException()

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        with pytest.raises(FooBaseException):
            await foo()

    call_record, exception_record = log_capture_fixture.records
    assert call_record.levelname == 'DEBUG'
    assert exception_record.levelname == 'DEBUG'


@pytest.mark.asyncio
async def test_method_call_level_receives_self(log_capture_fixture: pytest.LogCaptureFixture) -> None:
    foos: list[Foo] = []

    def call_level(foo: Foo, bar: int) -> log.T.Level:
        foos.append(foo)
        return 'INFO'

    class Foo:
        @log.T(call_level=call_level)
        async def foo(self, bar: int) -> int:
            return bar

    foo = Foo()
    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        assert await foo.foo(3) == 3

    assert foos == [foo]
    assert log_capture_fixture.records[0].levelname == 'INFO'


@pytest.mark.asyncio
async def test_classmethod_call_level_receives_cls(log_capture_fixture: pytest.LogCaptureFixture) -> None:
    clses: list[type[Foo]] = []

    def call_level(cls: type[Foo], bar: int) -> log.T.Level:
        clses.append(cls)
        return 'INFO'

    class Foo:
        @classmethod
        @log.T(call_level=call_level)
        async def foo(cls, bar: int) -> int:
            return bar

    with log_capture_fixture.at_level(logging.DEBUG, logger=__name__):
        assert await Foo().foo(3) == 3

    assert clses == [Foo]
    assert log_capture_fixture.records[0].levelname == 'INFO'
