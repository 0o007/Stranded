__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[LR, RR](self, f: F[[LR], RR], /) -> coordinator.created.T[LR, RR]:
        return coordinator.creating.T().to_created_t(f=f)
