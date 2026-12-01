__all__ = ['T']

import collections
import dataclasses
import typing

from .. import cons, snoc
from . import valuer, errorer, sender, stepper

lazy from . import stopper_coordinator


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    _stepper_t_cons_t: cons.T[stepper.T]
    _stepper_t_snoc_t: snoc.T[stepper.T]

    def __iter__(self) -> collections.abc.Iterator[stepper.T]:
        yield from self._stepper_t_cons_t
        yield from self._stepper_t_snoc_t

    @typing.overload
    def __or__[B_](self, t: T[B, B_], /) -> T[A, B_]: ...
    @typing.overload
    def __or__[B_](self, stopper_coordinator_t: stopper_coordinator.T[B_], /) -> T[A, B | B_]: ...
    def __or__[B_, C_](self, t_or_stopper_coordinator_t: T[B, B_] | stopper_coordinator.T[B_], /) -> T[A, C_]:
        stepper_t_snoc_t = self._stepper_t_snoc_t
        for stepper_t in t_or_stopper_coordinator_t:
            stepper_t_snoc_t += stepper_t
        return T(_stepper_t_cons_t=self._stepper_t_cons_t, _stepper_t_snoc_t=stepper_t_snoc_t)

    def __ror__(self, sender_t: sender.T[A], /) -> sender.T[B]:
        sender_t_ = typing.cast(sender.T[object], sender_t)
        for stepper_t in self:
            sender_t_ += stepper_t
        return typing.cast(sender.T[B], sender_t_)

    @staticmethod
    def of_valuer_t[A_, B_](valuer_t: valuer.T[A_, B_], /) -> T[A_, B_]:
        return T(_stepper_t_cons_t=cons.T.of(), _stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, valuer_t)))

    @staticmethod
    def of_errorer_t[A_: Exception, B_](errorer_t: errorer.T[A_, B_], /) -> T[B_, B_]:
        return T(_stepper_t_cons_t=cons.T.of(), _stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, errorer_t)))
