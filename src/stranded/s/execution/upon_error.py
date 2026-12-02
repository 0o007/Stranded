__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator, errorer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, f: F[[Exception], A_], /) -> coordinator.T[A_, A_]:
        return coordinator.T.of_errorer_t(errorer.T(a_type=Exception, f=f))
