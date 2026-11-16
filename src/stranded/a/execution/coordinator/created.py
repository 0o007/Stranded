__all__ = ['T']

import collections
import dataclasses
import typing

from ... import cons, F, snoc
from .. import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    f_cons_t: cons.T[F[[object], object]]
    f_snoc_t: snoc.T[F[[object], object]]

    def __iter__(self) -> collections.abc.Iterator[F[[object], object]]:
        yield from (f for f in self.f_cons_t)
        yield from (f for f in self.f_snoc_t)

    def __or__[A_](self, t: T[B, A_], /) -> T[A, A_]:
        f_cons_t, f_snoc_t = self.f_cons_t, self.f_snoc_t
        for f in t:
            f_snoc_t = f_snoc_t + f
        return T(f_cons_t=f_cons_t, f_snoc_t=f_snoc_t)

    def __ror__(
        self,
        sender_created_t: sender.created.T[A],
        /,
    ) -> sender.created.T[B]:
        f_snoc_t = sender_created_t.f_snoc_t
        for f in self:
            f_snoc_t = f_snoc_t + f
        return sender.created.T(f=sender_created_t.f, f_snoc_t=f_snoc_t)
