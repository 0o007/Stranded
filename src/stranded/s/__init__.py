__all__ = ['F']


import typing


type F[**P, R] = typing.Callable[P, R]
