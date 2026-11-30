__all__ = ['cli', 'cons', 'decoration', 'execution', 'F', 'snoc', 'state']

lazy from . import cli, cons, decoration, execution, snoc, state

import typing


type F[**P, R] = typing.Callable[P, typing.Coroutine[object, typing.Never, R]]
