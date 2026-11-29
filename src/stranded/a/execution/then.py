__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import valuer, coordinator


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[LR, RR](self, f: F[[LR], RR], /) -> coordinator.T[LR, RR]:
        return coordinator.T.of_valuer_t(valuer.T(f=f))
