__all__ = ['T']

import asyncio
import collections
import dataclasses
import typing

from .. import snoc
from . import valuer, errorer, scheduler, sender, stepper, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    _stepper_t_snoc_t: snoc.T[stepper.T]

    def __iter__(self) -> collections.abc.Iterator[stepper.T]:
        return iter(self._stepper_t_snoc_t)

    @typing.overload
    def __or__[A_, B_](self: T[scheduler.T, typing.Never], t: T[A_, B_], /) -> T[A_, B_]: ...
    @typing.overload
    def __or__(self, t: T[scheduler.T, typing.Never], /) -> T[A, B]: ...
    @typing.overload
    def __or__[A_, B_](self: T[asyncio.CancelledError, A_], t: T[A_, B_], /) -> T[A_, B_]: ...
    @typing.overload
    def __or__[A_, B_](self: T[Exception, A_], t: T[A_, B_], /) -> T[A_, B_]: ...
    @typing.overload
    def __or__[A_](self, t: T[B, A_], /) -> T[A, A_]: ...
    @typing.overload
    def __or__[A_](self, t: T[asyncio.CancelledError, A_], /) -> T[A, B | A_]: ...
    @typing.overload
    def __or__[A_](self, t: T[Exception, A_], /) -> T[A, B | A_]: ...
    def __or__[A_, B_](self, t: T[A_, B_], /) -> T[A_, B_] | T[A, B_] | T[A, B | B_]:
        stepper_t_snoc_t = self._stepper_t_snoc_t
        for stepper_t in t:
            stepper_t_snoc_t += stepper_t
        return T(_stepper_t_snoc_t=stepper_t_snoc_t)

    @typing.overload
    def __ror__[A_](self: T[scheduler.T, typing.Never], sender_t: sender.T[A_], /) -> sender.T[A_]: ...
    @typing.overload
    def __ror__(self, sender_t: sender.T[A], /) -> sender.T[B]: ...
    @typing.overload
    def __ror__[A_, B_](self: T[asyncio.CancelledError, B_], sender_t: sender.T[A_], /) -> sender.T[A_ | B_]: ...
    @typing.overload
    def __ror__[A_, B_](self: T[Exception, B_], sender_t: sender.T[A_], /) -> sender.T[A_ | B_]: ...
    def __ror__[A_, B_, C_](self: T[A_, B_], sender_t: sender.T[C_], /) -> sender.T[B_] | sender.T[C_ | B_]:
        sender_t_ = typing.cast(sender.T[object], sender_t)
        for stepper_t in self:
            sender_t_ += stepper_t
        return typing.cast(sender.T[B_], sender_t_)

    @staticmethod
    def of_valuer_t[A_, B_](valuer_t: valuer.T[A_, B_], /) -> T[A_, B_]:
        return T(_stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, valuer_t)))

    @staticmethod
    def of_errorer_t[A_: Exception, B_](errorer_t: errorer.T[A_, B_], /) -> T[Exception, B_]:
        return T(_stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, errorer_t)))

    @staticmethod
    def of_scheduler_t(scheduler_t: scheduler.T, /) -> T[scheduler.T, typing.Never]:
        return T(_stepper_t_snoc_t=snoc.T.of_last(scheduler_t))

    @staticmethod
    def of_stopper_t[A_](stopper_t: stopper.T[A_], /) -> T[asyncio.CancelledError, A_]:
        return T(_stepper_t_snoc_t=snoc.T.of_last(typing.cast(stepper.T, stopper_t)))
