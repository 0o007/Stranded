__all__ = ['T']

import dataclasses
import inspect
import typing

from .. import F
from . import executor


@typing.final
@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AScheduleF[R]:
    executor_created_t: executor.created.T
    f: F[[], R]

    async def __call__(self) -> R:
        return await self.executor_created_t(self.f)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    executor_created_t: executor.created.T

    def __call__[R](self, f: F[[], R], /) -> F[[], R]:
        return _AScheduleF(executor_created_t=self.executor_created_t, f=f)
