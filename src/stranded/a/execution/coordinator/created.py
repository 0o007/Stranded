__all__ = ['T']

import dataclasses
import inspect

from ... import F
from . import creating


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    fs_tuple: tuple[F[P, object], *tuple[F[[object], object], ...], F[[object], R]]

    async def __call__(self, *p_args: P.args, **p_kwargs: P.kwargs) -> R:
        r = await self.fs_tuple[0](*p_args, **p_kwargs)
        for f in self.fs_tuple[1:-1]:
            r = await f(r)
        return await self.fs_tuple[-1](r)

    def __or__[R_](self, t: T[[object], R_]) -> T[P, R_]:
        return NotImplemented if not isinstance(t, T) else creating.T().to_created_t(fs_tuple=(self, t))
