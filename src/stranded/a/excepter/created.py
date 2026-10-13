__all__ = ['T']

import typing


class BaseAExcepterCreated[**Param, Ret](typing.Protocol):
    async def __call__(self, *, base_exception: BaseException) -> None: ...


type T[**Param, Ret] = BaseAExcepterCreated[Param, Ret]
