__all__ = ['excepter', 'F']

lazy from . import excepter

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
