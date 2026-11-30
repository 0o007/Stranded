__all__ = ['T']

import typing

from ... import F
from .. import excepter, returner


class T[**P, R](typing.Protocol):
    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[excepter.created.T[P, R], returner.created.T[P, R]] | F[[], R]: ...

    def __get__(self, instance: object, owner: type[object] | None = None) -> T[..., R]: ...
