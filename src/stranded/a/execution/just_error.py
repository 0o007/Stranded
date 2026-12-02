__all__ = ['T']

import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class F:
    exception: Exception

    async def __call__(self) -> typing.Never:
        raise self.exception


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self, exception: Exception, /) -> sender.T[typing.Never]:
        return sender.T.of_f(F(exception=exception))
