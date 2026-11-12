__all__ = ['T']

import collections
import dataclasses
import typing

from ... import F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    type Value[A_] = tuple[F[[], object], *tuple[F[[object], object], ...], F[[object], A_]]
    value: Value[A]

    def __await__(self) -> collections.abc.Generator[object, None, A]:
        a = yield from self.value[0]().__await__()
        for f in self.value[1:-1]:
            a = yield from f(a).__await__()
        return (yield from self.value[-1](a).__await__())
