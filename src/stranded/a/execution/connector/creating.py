__all__ = ['T']

import dataclasses
import typing

from ... import cons, F
from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t[A_](
        self,
        *,
        f: F[[], object],
        f_cons_t: cons.T[F[[object], object]],
    ) -> created.T[A_]:
        return created.T(f=f, f_cons_t=f_cons_t)
