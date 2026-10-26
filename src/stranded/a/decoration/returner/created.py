__all__ = ['T']

import typing


class T[**P, R](typing.Protocol):
    async def __call__(self, *, r: R) -> None: ...
