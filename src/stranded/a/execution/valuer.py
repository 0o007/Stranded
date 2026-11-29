__all__ = ['T']

import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    f: F[[A], B]
