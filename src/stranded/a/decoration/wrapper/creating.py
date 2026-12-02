__all__ = ['T']

import typing

from ... import F
from . import created


class T(typing.Protocol):
    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> created.T[P_, R_]: ...
