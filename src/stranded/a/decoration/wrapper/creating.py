__all__ = ['T']

import typing

from ... import F
from . import created


class T(typing.Protocol):
    def to_created_t[**P, R](self, *, f: F[P, R]) -> created.T[P, R]: ...
