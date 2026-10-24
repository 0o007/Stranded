from __future__ import annotations

import abc
import dataclasses
import sys
import typing

from ...builtins import exception_


class Exception(exception_.Exception): ...  # noqa


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol): ...


P = composer_.P
Raise = composer_.Raise
Return = composer_.Return
Stop = composer_.Stop


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], abc.ABC):
    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        if self.enter.n_retried < self.enter.composer.n and isinstance(value, Raise):  # type: ignore[attr-defined]
            return dataclasses.replace(self.enter, n_retried=self.enter.n_retried + 1), self.enter.p  # type: ignore[attr-defined, call-arg]

        return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], abc.ABC):
    n_retried: int = 0
    p: P[PT] | None = None

    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        match value:
            case P() as p_:
                new_self = dataclasses.replace(self, p=p_)
                return new_self.composer.Exit(enter=new_self), self.composee
            case _: return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Retry[**PT, RT](composer_.Composing[PT, RT], abc.ABC):
    n: int = sys.maxsize


Composer = Retry
