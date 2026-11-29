__all__ = ['T']

import dataclasses
import typing

from .. import F, snoc
from . import valuer, errorer, stepper, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, HasValue: bool = bool]:
    _f: F[[], object]
    _stepper_t_snoc_t: snoc.T[stepper.T, HasValue]

    @typing.overload
    def __add__[A_](self, valuer_t: valuer.T[A, A_], /) -> T[A_, typing.Literal[True]]: ...
    @typing.overload
    def __add__[A_: Exception](self, errorer_t: errorer.T[A_, A], /) -> T[A, typing.Literal[True]]: ...
    @typing.overload
    def __add__(self, stopper_t: stopper.T[A], /) -> T[A, typing.Literal[True]]: ...
    def __add__[A_: Exception, B_](
        self,
        stepper_t: valuer.T[A, object] | errorer.T[A_, A] | stopper.T[A],
        /,
    ) -> T[B_, typing.Literal[True]]:
        return T(_f=self._f, _stepper_t_snoc_t=self._stepper_t_snoc_t + typing.cast(stepper.T, stepper_t))

    @staticmethod
    def of_f[A_](f: F[[], A_], /) -> T[A_, typing.Literal[False]]:
        return T(_f=f, _stepper_t_snoc_t=snoc.T.of())
