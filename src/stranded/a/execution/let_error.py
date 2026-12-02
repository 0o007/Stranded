__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator, errorer, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ALetErrorF[A]:
    f: F[[Exception], sender.T[A]]

    async def __call__(self, exception: Exception, /) -> A:
        sender_t = await self.f(exception)
        return await sender_t


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, f: F[[Exception], sender.T[A_]], /) -> coordinator.T[Exception, A_]:
        return coordinator.T.of_errorer_t(errorer.T(a_type=Exception, f=_ALetErrorF(f=f)))
