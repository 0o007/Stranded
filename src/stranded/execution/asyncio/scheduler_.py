from __future__ import annotations

import asyncio
import dataclasses
import inspect
import typing

from ...asyncio import composing
from ..abc import scheduler_


Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], scheduler_.Composee[PT, RT], typing.Protocol): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], scheduler_.Connect[PT, RT]): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], scheduler_.Exit[PT, RT]): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], scheduler_.Enter[PT, RT]):
    @typing.overload  # type: ignore[override]
    async def __call__(self, value: P[PT], /) -> tuple[composer_.Exit[PT, RT], composer_.Composee[PT, RT]]: ...
    @typing.overload
    async def __call__(self, value: Raise | Return[RT] | Stop, /) -> tuple[()]: ...
    async def __call__(
        self, value: P[PT] | Raise | Return[RT] | Stop, /,
    ) -> tuple[composer_.Exit[PT, RT], composer_.Composee[PT, RT]] | tuple[()]:
        if not isinstance(value, P):
            return ()
        scheduler: Scheduler[PT, RT] = typing.cast('Scheduler[PT, RT]', self.composer)
        inner = self.composee

        async def wrapped(*args: typing.Any, **kwargs: typing.Any) -> typing.Any:
            return await scheduler.submit_async(inner, args, kwargs)

        return self.composer.Exit(enter=self), typing.cast(composer_.Composee[PT, RT], wrapped)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], scheduler_.Composed[PT, RT]): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Scheduler[**PT = ..., RT = typing.Any](composer_.Composing[PT, RT], scheduler_.Scheduler[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed

    loop: asyncio.AbstractEventLoop | None = None

    def submit_sync(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any:
        if inspect.iscoroutinefunction(f):
            return asyncio.run(f(*args, **kwargs))
        return f(*args, **kwargs)

    async def submit_async(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any:
        if inspect.iscoroutinefunction(f):
            coro = f(*args, **kwargs)
            if self.loop is None or self.loop is asyncio.get_running_loop():
                return await asyncio.ensure_future(coro)
            future = asyncio.run_coroutine_threadsafe(coro, self.loop)
            return await asyncio.wrap_future(future)
        return f(*args, **kwargs)
