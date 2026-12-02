__all__ = ['T']

import concurrent.futures
import dataclasses
import functools
import typing

from .. import F
from . import valuer, errorer, sender, stopper

lazy from . import connector


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SReceiverStoppedF:
    cancelled_error: concurrent.futures.CancelledError
    f: F[[concurrent.futures.CancelledError], object]

    def __call__(self) -> object:
        try:
            raise self.cancelled_error
        except concurrent.futures.CancelledError:
            return self.f(self.cancelled_error)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    _valuer_t_t_tuple_or_none: tuple[valuer.T[A, object], T[object, B]] | None
    _errorer_t_t_tuple_or_none: tuple[errorer.T[Exception, object], T[object, B]] | None
    _stopper_t_t_tuple_or_none: tuple[stopper.T[object], T[object, B]] | None

    @typing.overload
    def __radd__[A_](self, valuer_t: valuer.T[A_, A], /) -> T[A_, B]: ...
    @typing.overload
    def __radd__[A_: Exception](self, errorer_t: errorer.T[A_, A], /) -> T[A, B]: ...
    @typing.overload
    def __radd__(self, stopper_t: stopper.T[A], /) -> T[A, B]: ...
    def __radd__[A_: Exception, B_](
        self,
        stepper_t: valuer.T[B_, A] | errorer.T[A_, A] | stopper.T[A],
        /,
    ) -> T[B_, B]:
        t = typing.cast(T[object, B], self)
        b_t = typing.cast(T[B_, B], self)
        match stepper_t:
            case valuer.T() as valuer_t:
                return dataclasses.replace(b_t, _valuer_t_t_tuple_or_none=(valuer_t, t))
            case errorer.T() as errorer_t:
                return dataclasses.replace(b_t, _errorer_t_t_tuple_or_none=(errorer_t, t))
            case stopper.T() as stopper_t:
                return dataclasses.replace(b_t, _stopper_t_t_tuple_or_none=(stopper_t, t))

    def __ror__(self, sender_t: sender.T[A], /) -> connector.T[B]:
        t = typing.cast(T[object, B], self)
        for stepper_t in reversed(sender_t._stepper_t_snoc_t):
            t = stepper_t + t
        return connector.T(f=sender_t._f, receiver_t=t)

    @staticmethod
    def of() -> T[A, A]:
        return T(_valuer_t_t_tuple_or_none=None, _errorer_t_t_tuple_or_none=None, _stopper_t_t_tuple_or_none=None)

    def set_error(self, exception: Exception, /) -> tuple[F[[], object], T[object, B]] | None:
        errorer_t_t_tuple_or_none = self._errorer_t_t_tuple_or_none
        while errorer_t_t_tuple_or_none is not None:
            errorer_t, t = errorer_t_t_tuple_or_none
            if isinstance(exception, errorer_t.a_type):
                return functools.partial(errorer_t.f, exception), t
            errorer_t_t_tuple_or_none = t._errorer_t_t_tuple_or_none
        return None

    def set_stopped(
        self,
        cancelled_error: concurrent.futures.CancelledError,
        /,
    ) -> tuple[F[[], object], T[object, B]] | None:
        if self._stopper_t_t_tuple_or_none is None:
            return None
        stopper_t, t = self._stopper_t_t_tuple_or_none
        return _SReceiverStoppedF(cancelled_error=cancelled_error, f=stopper_t.f), t

    def set_value(self, a: A, /) -> tuple[F[[], object], T[object, B]] | None:
        if self._valuer_t_t_tuple_or_none is None:
            return None
        valuer_t, t = self._valuer_t_t_tuple_or_none
        return functools.partial(valuer_t.f, a), t
