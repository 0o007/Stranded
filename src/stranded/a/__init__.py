__all__ = ['decoration', 'execution', 'F']

lazy from . import decoration, execution

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
