__all__ = ['T']

import collections
import dataclasses
import typing

from .. import F, snoc, state
from . import valuer, errorer, scheduler, stepper, stopper

lazy from . import connector


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, State: state.T = state.T]:
    _f: F[[], object]
    _stepper_t_snoc_t: snoc.T[stepper.T, State]

    @typing.overload
    def __add__[A_](self, valuer_t: valuer.T[A, A_], /) -> T[A_, state.non_empty.T]: ...
    @typing.overload
    def __add__[A_: Exception, B_](self, errorer_t: errorer.T[A_, B_], /) -> T[A | B_, state.non_empty.T]: ...
    @typing.overload
    def __add__[A_](self, stopper_t: stopper.T[A_], /) -> T[A | A_, state.non_empty.T]: ...
    @typing.overload
    def __add__(self, scheduler_t: scheduler.T, /) -> T[A, state.non_empty.T]: ...
    def __add__[A_: Exception, B_](
        self,
        stepper_t: valuer.T[A, object] | errorer.T[A_, object] | stopper.T[object] | scheduler.T,
        /,
    ) -> T[B_, state.non_empty.T]:
        return T(_f=self._f, _stepper_t_snoc_t=self._stepper_t_snoc_t + typing.cast(stepper.T, stepper_t))

    def __await__(self) -> collections.abc.Generator[object, None, A]:
        return connector.T.of_sender_t(self).__await__()

    @staticmethod
    def of_f[A_](f: F[[], A_], /) -> T[A_, state.empty.T]:
        return T(_f=f, _stepper_t_snoc_t=snoc.T.of())
