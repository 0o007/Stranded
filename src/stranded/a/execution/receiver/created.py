__all__ = ['T']

import typing


class T[B, C](typing.Protocol):
    async def __call__(self, b: B, /) -> C: ...
