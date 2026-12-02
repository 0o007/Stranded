__all__ = ['T']

import asyncio
import dataclasses
import typing

from .. import F
from . import coordinator, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, f: F[[asyncio.CancelledError], A_], /) -> coordinator.T[asyncio.CancelledError, A_]:
        return coordinator.T.of_stopper_t(stopper.T(f=f))
