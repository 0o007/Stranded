__all__ = ['T']

import dataclasses
import typing

from . import coordinator, scheduler


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, scheduler_t: scheduler.T, /) -> coordinator.T[scheduler.T, typing.Never]:
        return coordinator.T.of_scheduler_t(scheduler_t)
