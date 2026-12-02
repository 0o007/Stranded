__all__ = ['T']

import asyncio
import dataclasses
import typing

from .. import F
from . import coordinator, sender, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ALetStoppedF[A]:
    f: F[[asyncio.CancelledError], sender.T[A]]

    async def __call__(self, cancelled_error: asyncio.CancelledError, /) -> A:
        sender_t = await self.f(cancelled_error)
        return await sender_t


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](
        self,
        f: F[[asyncio.CancelledError], sender.T[A_]],
        /,
    ) -> coordinator.T[asyncio.CancelledError, A_]:
        return coordinator.T.of_stopper_t(stopper.T(f=_ALetStoppedF(f=f)))
