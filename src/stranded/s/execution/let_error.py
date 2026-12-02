__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import connector, coordinator, errorer, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SLetErrorF[A]:
    f: F[[Exception], sender.T[A]]

    def __call__(self, exception: Exception, /) -> A:
        return connector.T.of_sender_t(self.f(exception))()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A_](self, f: F[[Exception], sender.T[A_]], /) -> coordinator.T[Exception, A_]:
        return coordinator.T.of_errorer_t(errorer.T(a_type=Exception, f=_SLetErrorF(f=f)))
