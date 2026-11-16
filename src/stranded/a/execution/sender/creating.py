__all__ = ['T']

import dataclasses
import typing

from ... import F, snoc
from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t[A_](self, *, f: F[[], A_]) -> created.T[A_]:
        return created.T(f=f, f_snoc_t=snoc.T())
