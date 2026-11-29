__all__ = ['cons', 'excepter', 'F', 'returner', 'snoc', 'wrapper']

lazy from . import cons, excepter, returner, snoc, wrapper

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
