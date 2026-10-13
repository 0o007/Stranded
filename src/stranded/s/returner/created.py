__all__ = ['T']

import typing


class BaseSReturnerCreated[**Param, Ret](typing.Protocol):
    def __call__(self, *, ret: Ret) -> None: ...


type T[**Param, Ret] = BaseSReturnerCreated[Param, Ret]
