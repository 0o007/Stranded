__all__ = ['T']

import typing


type T[**Param, Ret] = typing.Callable[Param, Ret]
