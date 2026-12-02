__all__ = ['T']

import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SJustErrorF:
    exception: Exception

    def __call__(self) -> typing.Never:
        raise self.exception


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, exception: Exception, /) -> sender.T[typing.Never]:
        return sender.T.of_f(_SJustErrorF(exception=exception))
