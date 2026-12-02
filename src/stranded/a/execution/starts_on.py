__all__ = ['T']

import dataclasses
import typing

from .. import F, state
from . import schedule, scheduler, sender, valuer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AStartsOnF[A]:
    f: F[[], A]

    async def __call__(self, none: None, /) -> A:
        return await self.f()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, scheduler_t: scheduler.T, sender_t: sender.T[A_], /) -> sender.T[A_, state.non_empty.T]:
        sender_t_: sender.T[object, state.non_empty.T] = (
            schedule.T()(scheduler_t) + valuer.T(f=_AStartsOnF(f=sender_t._f))
        )
        for stepper_t in sender_t._stepper_t_snoc_t:
            sender_t_ += stepper_t
        return typing.cast(sender.T[A_, state.non_empty.T], sender_t_)
