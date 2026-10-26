__all__ = ['T']

import dataclasses
import inspect
import typing

from ... import F
from . import created


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    f: F[P, R]

    @typing.overload
    def __ror__[**P_, M_](self: T[[M_], R], t: T[P_, M_]) -> T[P_, R]: ...
    @typing.overload
    def __ror__[**P_, M_](self: T[[M_], R], created_t: created.T[M_]) -> created.T[R]: ...
    def __ror__[**P_, M_](self: T[[M_], R], t_or_created_t: T[P_, M_] | created.T[M_]) -> T[P_, R] | created.T[R]:
        match t_or_created_t:
            case T() as t:
                return t
            case created.T() as created_t:
                return created_t


    def to_created_t[A](self, *, f: F[[], A]) -> created.T[R]: ...

