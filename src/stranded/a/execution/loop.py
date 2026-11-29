__all__ = ['T']

import asyncio
import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class T:
    abstract_event_loop: asyncio.AbstractEventLoop

    async def __call__[R](self, f: F[[], R], /) -> R:
        if asyncio.get_running_loop() is self.abstract_event_loop:
            return await f()
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(f(), self.abstract_event_loop))
