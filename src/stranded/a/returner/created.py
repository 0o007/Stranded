__all__ = ['T']

import typing


class BaseAReturnerCreated[**Param, Ret](typing.Protocol):
    async def __call__(self, *, ret: Ret) -> None: ...


type T[**Param, Ret] = BaseAReturnerCreated[Param, Ret]
