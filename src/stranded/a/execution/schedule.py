__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import executor


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AScheduleF[R]:
    executor_t: executor.T
    f: F[[], R]

    async def __call__(self) -> R:
        return await self.executor_t(self.f)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    executor_t: executor.T

    def __call__[R_](self, f: F[[], R_], /) -> F[[], R_]:
        return _AScheduleF(executor_t=self.executor_t, f=f)
