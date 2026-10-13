__all__ = ['T']

import typing


class BaseSCached[**Param, Ret](typing.Protocol):
    def __call__(self) -> Ret: ...


type T[**Param, Ret] = BaseSCached[Param, Ret]
