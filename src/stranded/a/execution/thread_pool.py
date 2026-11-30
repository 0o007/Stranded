__all__ = ['T']

import asyncio
import concurrent.futures
import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _AThreadPoolRunner[R]:
    f: F[[], R]

    def __call__(self) -> R:
        return asyncio.run(self.f())


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class T:
    thread_pool_executor: concurrent.futures.ThreadPoolExecutor

    async def __call__[R](self, f: F[[], R], /) -> R:
        return await asyncio.wrap_future(self.thread_pool_executor.submit(_AThreadPoolRunner(f)))
