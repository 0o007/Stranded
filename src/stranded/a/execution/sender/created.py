__all__ = ['T']

import dataclasses
import typing

from ... import F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    type Value[A_] = tuple[T[object], F[[object], A_]] | F[[], A_]
    value: Value[A]

    def with_f[A_](self, f: F[[A], A_]) -> T[A_]:
        return T(value=(typing.cast(T[object], self), typing.cast(F[[object], A_], f)))
