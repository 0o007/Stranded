__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from . import coordinator, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SStoppedAsErrorF:
    exception: Exception

    def __call__(self, cancelled_error: concurrent.futures.CancelledError, /) -> typing.Never:
        raise self.exception


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, exception: Exception, /) -> coordinator.T[concurrent.futures.CancelledError, typing.Never]:
        return coordinator.T.of_stopper_t(stopper.T(f=_SStoppedAsErrorF(exception=exception)))
