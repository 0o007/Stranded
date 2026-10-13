__all__ = ['T']

import typing


class BaseSExcepterCreated[**Param, Ret](typing.Protocol):
    def __call__(self, *, base_exception: BaseException) -> None: ...


type T[**Param, Ret] = BaseSExcepterCreated[Param, Ret]
