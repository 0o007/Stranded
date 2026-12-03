__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from . import coordinator, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SStoppedAsOptionalF:
    def __call__(self, cancelled_error: concurrent.futures.CancelledError, /) -> None:
        return None


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self) -> coordinator.T[concurrent.futures.CancelledError, None]:
        return coordinator.T.of_stopper_t(stopper.T(f=_SStoppedAsOptionalF()))
