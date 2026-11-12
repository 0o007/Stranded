__all__ = ['cons', 'decoration', 'execution', 'F', 'snoc']

lazy from . import cons, decoration, execution, snoc

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
