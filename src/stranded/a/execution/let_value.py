__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator, sender, valuer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ALetValueF[A, B]:
    f: F[[A], sender.T[B]]

    async def __call__(self, a: A, /) -> B:
        sender_t = await self.f(a)
        return await sender_t


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_, B_](self, f: F[[A_], sender.T[B_]], /) -> coordinator.T[A_, B_]:
        return coordinator.T.of_valuer_t(valuer.T(f=_ALetValueF(f=f)))
