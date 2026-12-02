__all__ = ['T']

import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AJustF[A]:
    a: A

    async def __call__(self) -> A:
        return self.a


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, a: A_, /) -> sender.T[A_]:
        return sender.T.of_f(_AJustF(a=a))
