__all__ = ['cons', 'excepter', 'F', 'returner', 'snoc', 'subordinator', 'wrapper']

lazy from . import cons, excepter, returner, snoc, subordinator, wrapper

import typing


type F[**P, R] = typing.Callable[P, R]
