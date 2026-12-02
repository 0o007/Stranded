__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from .. import F
from . import connector, coordinator, sender, stopper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SLetStoppedF[A]:
    f: F[[concurrent.futures.CancelledError], sender.T[A]]

    def __call__(self, cancelled_error: concurrent.futures.CancelledError, /) -> A:
        return connector.T.of_sender_t(self.f(cancelled_error))()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](
        self,
        f: F[[concurrent.futures.CancelledError], sender.T[A_]],
        /,
    ) -> coordinator.T[concurrent.futures.CancelledError, A_]:
        return coordinator.T.of_stopper_t(stopper.T(f=_SLetStoppedF(f=f)))
