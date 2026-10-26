__all__ = ['excepter', 'F', 'returner', 'subordinator', 'wrapper']

lazy from . import excepter, returner, subordinator, wrapper

import typing


type F[**P, R] = typing.Callable[P, R]
