__all__ = ['T']

import asyncio
import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class F:
    async def __call__(self) -> typing.Never:
        raise asyncio.CancelledError


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self) -> sender.T[typing.Never]:
        return sender.T.of_f(F())
