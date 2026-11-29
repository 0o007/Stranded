__all__ = ['cons', 'excepter', 'execution', 'F', 'returner', 'snoc', 'subordinator', 'wrapper']

lazy from . import cons, excepter, execution, returner, snoc, subordinator, wrapper

import typing


type F[**P, R] = typing.Callable[P, R]
