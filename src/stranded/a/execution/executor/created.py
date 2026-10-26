__all__ = ['T']

import typing

from ... import F


class T(typing.Protocol):
    async def __call__[R](self, f: F[[], R], /) -> R: ...
