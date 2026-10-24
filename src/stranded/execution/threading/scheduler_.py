from __future__ import annotations

import asyncio
import atexit
import concurrent.futures
import dataclasses
import functools
import inspect
import typing

from ...threading import composer_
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
    def __call__(self, value: P[PT], /) -> tuple[composer_.Exit[PT, RT], composer_.Composee[PT, RT]]: ...
    @typing.overload
    def __call__(self, value: Raise | Return[RT] | Stop, /) -> tuple[()]: ...
    def __call__(
        self, value: P[PT] | Raise | Return[RT] | Stop, /,
    ) -> tuple[composer_.Exit[PT, RT], composer_.Composee[PT, RT]] | tuple[()]:
        if not isinstance(value, P):
            return ()
        scheduler: Scheduler[PT, RT] = typing.cast('Scheduler[PT, RT]', self.composer)
        inner = self.composee

        def wrapped(*args: typing.Any, **kwargs: typing.Any) -> typing.Any:
            return scheduler.submit_sync(inner, args, kwargs)

        return self.composer.Exit(enter=self), typing.cast(composer_.Composee[PT, RT], wrapped)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], scheduler_.Composed[PT, RT]): ...


_thread_pools: dict[tuple[int | None, str], concurrent.futures.ThreadPoolExecutor] = {}


def _shared_thread_pool(
    max_workers: int | None,
    thread_name_prefix: str,
) -> concurrent.futures.ThreadPoolExecutor:
    key = (max_workers, thread_name_prefix)
    pool = _thread_pools.get(key)
    if pool is None:
        pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix=thread_name_prefix,
        )
        _thread_pools[key] = pool
    return pool


def _shutdown_all() -> None:
    for pool in _thread_pools.values():
        pool.shutdown(wait=False)
    _thread_pools.clear()


atexit.register(_shutdown_all)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Scheduler[**PT = ..., RT = typing.Any](composer_.Composer[PT, RT], scheduler_.Scheduler[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed

    max_workers: int | None = None
    thread_name_prefix: str = 'stranded'

    def submit_sync(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any:
        pool = _shared_thread_pool(self.max_workers, self.thread_name_prefix)
        return pool.submit(f, *args, **kwargs).result()

    async def submit_async(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any:
        loop = asyncio.get_running_loop()
        pool = _shared_thread_pool(self.max_workers, self.thread_name_prefix)
        if inspect.iscoroutinefunction(f):
            def runner() -> typing.Any:
                return asyncio.run(f(*args, **kwargs))
            return await loop.run_in_executor(pool, runner)
        return await loop.run_in_executor(pool, functools.partial(f, *args, **kwargs))
