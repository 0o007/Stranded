__all__ = ['T']

import dataclasses

from .. import F
from . import coordinator, executor


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AScheduleCreated:
    executor_created_t: executor.created.T

    async def __call__[R](self, r: R) -> R:
        return r

    def __ror__[**P, R](self, f: F[P, R], /) -> coordinator.created.T[P, R]:
        return coordinator.creating.T().to_created_t(fs_tuple=(f, self))


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AScheduleCreating:
    executor_created_t: executor.created.T

    def to_created_t(self) -> _AScheduleCreated:
        return _AScheduleCreated(executor_created_t=self.executor_created_t)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    executor_created_t: executor.created.T

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return _AScheduleCreating(executor_created_t=self.executor_created_t).to_created_t()

