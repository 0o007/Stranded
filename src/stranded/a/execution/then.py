__all__ = ['T']

import dataclasses

from .. import F
from . import coordinator


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AThenCreated[M, R]:
    f: F[[M], R]

    async def __call__(self, m: M, /) -> R:
        return await self.f(m)

    def __ror__[**P_](self, f: F[P_, M], /) -> coordinator.created.T[P_, R]:
        return coordinator.creating.T().to_created_t(fs_tuple=(f, self))


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AThenCreating:
    def to_created_t[M, R](self, f: F[[M], R]) -> _AThenCreated[M, R]:
        return _AThenCreated(f=f)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[M, R](self, f: F[[M], R], /) -> _AThenCreated[M, R]:
        return _AThenCreating().to_created_t(f=f)
