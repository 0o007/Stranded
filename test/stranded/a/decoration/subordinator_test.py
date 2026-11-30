import asyncio
import dataclasses
import inspect
import typing

import pytest

from stranded.a import F
from stranded.a.decoration import funnel, retry, subordinator, throttle
from stranded.a.decoration.cache.memory import lru


@dataclasses.dataclass(frozen=True, slots=True)
class Recorder:
    events: list[str] = dataclasses.field(default_factory=list)


@dataclasses.dataclass(frozen=True, slots=True)
class RecordingExcepterCreated:
    name: str
    recorder: Recorder

    async def __call__(self, *, base_exception: BaseException) -> bool:
        self.recorder.events.append(f'{self.name} except {base_exception!r}')
        return False


@dataclasses.dataclass(frozen=True, slots=True)
class RecordingReturnerCreated:
    name: str
    recorder: Recorder

    async def __call__(self, *, r: object) -> None:
        self.recorder.events.append(f'{self.name} return {r!r}')


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RecordingWrapperCreated:
    name: str
    raises: bool
    recorder: Recorder

    async def __call__(self, *args: object, **kwargs: object) -> tuple[RecordingExcepterCreated, RecordingReturnerCreated]:
        self.recorder.events.append(f'{self.name} call')
        if self.raises:
            raise ValueError(self.name)
        return RecordingExcepterCreated(self.name, self.recorder), RecordingReturnerCreated(self.name, self.recorder)

    def __get__(self, instance: object, owner: type[object] | None = None) -> RecordingWrapperCreated:
        return self


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RecordingWrapperCreating:
    name: str
    raises: bool = False
    recorder: Recorder

    def to_created_t(self, *, f: object) -> RecordingWrapperCreated:
        return RecordingWrapperCreated(name=self.name, raises=self.raises, recorder=self.recorder)


def recording[**P, R](
    name: str,
    recorder: Recorder,
    f: F[P, R],
    *,
    raises: bool = False,
) -> subordinator.created.T[P, R]:
    return subordinator.creating.T(
        wrapper_creating_t=RecordingWrapperCreating(name=name, raises=raises, recorder=recorder),
    ).to_created_t(f=f)


@pytest.mark.asyncio
async def test_wrappers_nest_outermost_first() -> None:
    recorder = Recorder()

    async def foo() -> int:
        recorder.events.append('foo')
        return 1

    composed = recording('outer', recorder, recording('inner', recorder, foo))
    assert await composed() == 1
    assert recorder.events == ['outer call', 'inner call', 'foo', 'inner return 1', 'outer return 1']


@pytest.mark.asyncio
async def test_exception_reaches_every_entered_wrapper() -> None:
    recorder = Recorder()

    async def foo() -> int:
        raise KeyError('foo')

    composed = recording('outer', recorder, recording('inner', recorder, foo))
    with pytest.raises(KeyError):
        await composed()
    assert recorder.events == [
        'outer call', 'inner call', "inner except KeyError('foo')", "outer except KeyError('foo')",
    ]


@pytest.mark.asyncio
async def test_wrapper_exception_reaches_outer_wrappers() -> None:
    recorder = Recorder()

    async def foo() -> int:
        return 1

    composed = recording('outer', recorder, recording('inner', recorder, foo, raises=True))
    with pytest.raises(ValueError):
        await composed()
    assert recorder.events == ['outer call', 'inner call', "outer except ValueError('inner')"]


@pytest.mark.asyncio
async def test_retry_reruns_only_inner_wrappers() -> None:
    recorder = Recorder()
    call_count = 0

    async def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise KeyError('foo')
        return call_count

    composed = recording('outer', recorder, retry.T(n=1)(recording('inner', recorder, foo)))
    assert await composed() == 2
    assert recorder.events == [
        'outer call', 'inner call', "inner except KeyError('foo')", 'inner call', 'inner return 2', 'outer return 2',
    ]


@pytest.mark.asyncio
async def test_rejected_throttle_releases_outer_throttle() -> None:

    @throttle.T()
    @throttle.T(max_waiting=0)
    async def foo() -> None: ...

    for _ in range(3):
        with pytest.raises(throttle.AThrottleException):
            await asyncio.wait_for(foo(), timeout=1)


@pytest.mark.asyncio
async def test_stacks_into_one_subordinator() -> None:

    @lru.T()
    @funnel.T()
    @retry.T()
    async def foo() -> None: ...

    assert isinstance(foo, subordinator.created.T)
    assert len(foo.wrapper_created_ts_tuple) == 3


@pytest.mark.asyncio
async def test_exposes_wrapped_metadata() -> None:

    async def foo(bar: int, *, baz: str = '') -> int:
        return bar

    composed = lru.T()(foo)
    assert typing.cast(object, getattr(composed, '__wrapped__')) is foo
    assert typing.cast(object, getattr(composed, '__name__')) == 'foo'
    assert typing.cast(object, getattr(composed, '__qualname__')) == foo.__qualname__
    assert inspect.signature(composed) == inspect.signature(foo)


@pytest.mark.asyncio
async def test_bound_method_signature_omits_self() -> None:

    class Foo:
        @lru.T()
        async def foo(self, bar: int) -> int:
            return bar

    assert list(inspect.signature(Foo().foo).parameters) == ['bar']
