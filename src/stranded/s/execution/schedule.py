__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import executor


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SScheduleF[R]:
    executor_t: executor.T
    f: F[[], R]

    def __call__(self) -> R:
        return self.executor_t(self.f)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    executor_t: executor.T

    def __call__[R](self, f: F[[], R], /) -> F[[], R]:
        return _SScheduleF(executor_t=self.executor_t, f=f)
