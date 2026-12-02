__all__ = ['T']

import typing

from .. import F


class T(typing.Protocol):
    async def __call__[R_](self, f: F[[], R_], /) -> R_: ...
