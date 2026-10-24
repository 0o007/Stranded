import asyncio
import dataclasses
import typing

from ..abc import lru_cache_
from ...asyncio import composing


Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], lru_cache_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Future[RT](lru_cache_.Future[RT]):
    future: asyncio.Future[RT] = dataclasses.field(default_factory=asyncio.Future)

    @typing.override
    def set_value(self, value: Return[RT] | Raise | Stop) -> None:
        match value:
            case Return(r=r): self.future.set_result(r)
            case Raise() as raise_: self.future.set_exception(raise_.exc_val)
            case Stop() as stop_: self.future.set_exception(stop_)

    @typing.override
    async def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> RT:
        return await self.future


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], lru_cache_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], lru_cache_.Exit[PT, RT, Future[RT]]):
    @typing.override
    async def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:  # type: ignore[override]
        match value:
            case P(): pass
            case Return() | Raise() | Stop(): self.future.set_value(value)

        return ()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], lru_cache_.Enter[PT, RT, Future[RT]]):
    # TODO: Dedup this with the threading version.
    @typing.override
    async def __call__(  # type: ignore[override]
        self, value: composer_.ValueT[PT, RT], /,
    ) -> composer_.StackT:
        match value:
            case P():
                key = self.create_key(*value.args, **value.kwargs)
                if (future := self.get_future(key)) is not None:
                    return future,
                future = self.set_future(key)
                return self.composer.Exit(enter=self, future=future, key=key), self.composee  # type: ignore[call-arg, return-value]
            case _: return ()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], lru_cache_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class LruCache[**PT = ..., RT = typing.Any](composer_.Composing[PT, RT], lru_cache_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit  # type: ignore[assignment]
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed

    @property
    @typing.override
    def future_t(self) -> type[Future[RT]]:
        return Future


Composer = LruCache
lru_cache = LruCache()
