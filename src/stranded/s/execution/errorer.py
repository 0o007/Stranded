__all__ = ['T']

import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A: Exception, B]:
    a_type: type[A]
    f: F[[A], B]
