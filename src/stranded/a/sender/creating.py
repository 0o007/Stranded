__all__ = ['T']

import typing

from .. import F
from . import created


class T(typing.Protocol):
    def to_created_t[A](self, *, f: F[[], A]) -> created.T[A]: ...
