__all__ = ['T']

import collections
import dataclasses
import typing

from ... import F, cons
from .. import connector, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    f_cons_t: cons.T[F[[object], object]]

    def __iter__(self) -> collections.abc.Iterator[F[[object], object]]:
        return iter(self.f_cons_t)

    def __ror__(self, sender_created_t: sender.created.T[A], /) -> connector.created.T[B]:
        f_cons_t = self.f_cons_t
        for f in reversed(sender_created_t.f_snoc_t):
            f_cons_t = f + f_cons_t
        return connector.creating.T().to_created_t(f=sender_created_t.f, f_cons_t=f_cons_t)

    def with_f[A_](self, f: F[[A_], A]) -> T[A_, B]:
        return T(f_cons_t=typing.cast(F[[object], object], f) + self.f_cons_t)
