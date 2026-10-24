__all__ = ['caller', 'excepter', 'F', 'returner', 'subordinator']

lazy from . import caller, excepter, returner, subordinator

import typing


type F[**P, R] = typing.Callable[P, R]
