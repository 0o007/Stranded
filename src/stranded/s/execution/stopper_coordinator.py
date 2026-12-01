__all__ = ['T']

import collections
import dataclasses
import typing

from .. import snoc
from . import coordinator, sender, stepper, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[B]:
    _stepper_t_snoc_t: snoc.T[stepper.T]

    def __iter__(self) -> collections.abc.Iterator[stepper.T]:
        return iter(self._stepper_t_snoc_t)

    @typing.overload
    def __or__[C](self, coordinator_t: coordinator.T[B, C], /) -> coordinator.T[B, C]: ...
    @typing.overload
    def __or__[B_](self, t: T[B_], /) -> T[B | B_]: ...
    def __or__[C, B_](
        self,
        coordinator_t_or_t: coordinator.T[B, C] | T[B_],
        /,
    ) -> coordinator.T[B, C] | T[B | B_]:
        match coordinator_t_or_t:
            case coordinator.T() as coordinator_t:
                stepper_t_cons_t = coordinator_t._stepper_t_cons_t
                for stepper_t in reversed(self._stepper_t_snoc_t):
                    stepper_t_cons_t = stepper_t + stepper_t_cons_t
                return coordinator.T(
                    _stepper_t_cons_t=stepper_t_cons_t,
                    _stepper_t_snoc_t=coordinator_t._stepper_t_snoc_t,
                )
            case T() as t:
                stepper_t_snoc_t = self._stepper_t_snoc_t
                for stepper_t in t:
                    stepper_t_snoc_t += stepper_t
                return T(_stepper_t_snoc_t=stepper_t_snoc_t)

    def __ror__[A](self, sender_t: sender.T[A], /) -> sender.T[A | B]:
        sender_t_ = typing.cast(sender.T[object], sender_t)
        for stepper_t in self:
            sender_t_ += stepper_t
        return typing.cast(sender.T[A | B], sender_t_)

    @staticmethod
    def of_stopper_t[B_](stopper_t: stopper.T[B_], /) -> T[B_]:
        return T(_stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, stopper_t)))
