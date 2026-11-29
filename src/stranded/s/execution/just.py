__all__ = ['T']

import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SJustF[A]:
    a: A

    def __call__(self) -> A:
        return self.a


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A](self, a: A, /) -> sender.T[A]:
        return sender.T.of_f(_SJustF(a=a))
