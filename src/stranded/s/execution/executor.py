__all__ = ['T']

import typing

from .. import F


class T(typing.Protocol):
    def __call__[R](self, f: F[[], R], /) -> R: ...
