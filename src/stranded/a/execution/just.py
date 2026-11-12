__all__ = ['T']

import dataclasses
import inspect
import typing

from . import sender


@typing.final
@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AJustF[A]:
    a: A

    async def __call__(self) -> A:
        return self.a


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A](self, a: A, /) -> sender.created.T[A]:
        return sender.creating.T().to_created_t(f=_AJustF(a=a))
