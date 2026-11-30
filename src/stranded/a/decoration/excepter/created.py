__all__ = ['T']

import typing


class T[**P, R](typing.Protocol):
    async def __call__(self, *, base_exception: BaseException) -> bool: ...
