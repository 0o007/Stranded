__all__ = ['T']

import dataclasses
import typing

from ... import F, snoc


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    f: F[[], object]
    f_snoc_t: snoc.T[F[[object], object]]
