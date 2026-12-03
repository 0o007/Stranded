__all__ = ['T']

import asyncio
import dataclasses
import datetime
import typing

from .. import state
from . import schedule, scheduler, sender, valuer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AScheduleAfterF:
    timedelta: datetime.timedelta

    async def __call__(self, none: None, /) -> None:
        await asyncio.sleep(self.timedelta.total_seconds())


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(
        self,
        scheduler_t: scheduler.T,
        timedelta: datetime.timedelta,
        /,
    ) -> sender.T[None, state.non_empty.T]:
        return schedule.T()(scheduler_t) + valuer.T(f=_AScheduleAfterF(timedelta=timedelta))
