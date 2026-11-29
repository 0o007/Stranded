__all__ = ['cons', 'excepter', 'F']

lazy from . import cons, excepter

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[typing.Any, typing.Any, R]]
