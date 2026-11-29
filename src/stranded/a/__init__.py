__all__ = ['cons', 'decoration', 'excepter', 'execution', 'F', 'returner', 'snoc', 'wrapper']

lazy from . import cons, decoration, excepter, execution, returner, snoc, wrapper

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
