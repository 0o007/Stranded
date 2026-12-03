__all__ = ['T']

import asyncio
import dataclasses
import typing

from . import coordinator, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AStoppedAsErrorF:
    exception: Exception

    async def __call__(self, cancelled_error: asyncio.CancelledError, /) -> typing.Never:
        raise self.exception


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, exception: Exception, /) -> coordinator.T[asyncio.CancelledError, typing.Never]:
        return coordinator.T.of_stopper_t(stopper.T(f=_AStoppedAsErrorF(exception=exception)))
