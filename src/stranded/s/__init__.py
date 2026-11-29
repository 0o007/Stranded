__all__ = ['cons', 'F', 'returner', 'snoc']

lazy from . import cons, returner, snoc

import typing


type F[**P, R] = typing.Callable[P, R]
