__all__ = ['T']

import typing

from ... import F


class T[M, R](typing.Protocol):
    def to_created_t[**P](self, *, f: F[P, M]) -> F[P, R]: ...
