__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator, errorer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A](self, f: F[[Exception], A], /) -> coordinator.T[A, A]:
        return coordinator.T.of_errorer_t(errorer.T(a_type=Exception, f=f))
