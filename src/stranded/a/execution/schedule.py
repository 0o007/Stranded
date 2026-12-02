__all__ = ['T']

import dataclasses
import typing

from .. import state
from . import just, scheduler, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, scheduler_t: scheduler.T, /) -> sender.T[None, state.non_empty.T]:
        return just.T()(None) + scheduler_t
