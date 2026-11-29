__all__ = ['cons', 'excepter', 'F', 'snoc']

lazy from . import cons, excepter, snoc

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
