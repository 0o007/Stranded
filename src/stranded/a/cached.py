__all__ = ['T']

import typing


class BaseACached[**Param, Ret](typing.Protocol):
    async def __call__(self) -> Ret: ...


type T[**Param, Ret] = BaseACached[Param, Ret]
