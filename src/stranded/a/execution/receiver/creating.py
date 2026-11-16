__all__ = ['T']

import dataclasses
import typing

from ... import F, cons
from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t[A_, B_](self, *, f: F[[A_], B_]) -> created.T[A_, B_]:
        return created.T(f_cons_t=typing.cast(F[[object], object], f) + cons.T[F[[object], object]]())
