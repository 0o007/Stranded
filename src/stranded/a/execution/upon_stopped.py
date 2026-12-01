__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import stopper, stopper_coordinator


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[B](self, f: F[[], B], /) -> stopper_coordinator.T[B]:
        return stopper_coordinator.T.of_stopper_t(stopper.T(f=f))
