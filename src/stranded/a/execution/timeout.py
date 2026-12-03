__all__ = ['T']

import dataclasses
import datetime
import typing

from . import timeouter


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, timedelta: datetime.timedelta, /) -> timeouter.T:
        return timeouter.T(timedelta=timedelta)
