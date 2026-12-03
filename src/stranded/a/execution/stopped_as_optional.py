__all__ = ['T']

import asyncio
import dataclasses
import typing

from . import coordinator, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AStoppedAsOptionalF:
    async def __call__(self, cancelled_error: asyncio.CancelledError, /) -> None:
        return None


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self) -> coordinator.T[asyncio.CancelledError, None]:
        return coordinator.T.of_stopper_t(stopper.T(f=_AStoppedAsOptionalF()))
