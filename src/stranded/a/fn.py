__all__ = ['T']

import typing


type T[**Param, Ret] = typing.Callable[Param, typing.Coroutine[typing.Any, typing.Any, Ret]]
