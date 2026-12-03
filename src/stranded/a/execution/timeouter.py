__all__ = ['T']

import asyncio
import dataclasses
import datetime
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ATimeouterF[A]:
    sender_t: sender.T[A]
    timedelta: datetime.timedelta

    async def __call__(self) -> A:
        async with asyncio.timeout(self.timedelta.total_seconds()):
            return await self.sender_t


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    timedelta: datetime.timedelta

    def __ror__[A_](self, sender_t: sender.T[A_], /) -> sender.T[A_]:
        return sender.T.of_f(_ATimeouterF(sender_t=sender_t, timedelta=self.timedelta))
