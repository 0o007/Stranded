__all__ = ['T']

import collections
import dataclasses
import typing

from ... import cons, F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    f: F[[], object]
    f_cons_t: cons.T[F[[object], object]]

    def __await__(self) -> collections.abc.Generator[object, None, A]:
        a = yield from self.f().__await__()
        for f in self.f_cons_t:
            a = yield from f(a).__await__()
        return typing.cast(A, a)
