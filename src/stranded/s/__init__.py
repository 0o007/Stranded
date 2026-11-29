__all__ = ['cons', 'F']

lazy from . import cons

import typing


type F[**P, R] = typing.Callable[P, R]
