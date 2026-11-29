__all__ = ['cons', 'F', 'snoc']

lazy from . import cons, snoc

import typing


type F[**P, R] = typing.Callable[P, R]
