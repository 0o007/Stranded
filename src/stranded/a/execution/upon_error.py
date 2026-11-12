__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import connector, receiver, sender


async def _a_identity_f[A](a: A, /) -> A:
    return a


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AUponErrorF[A]:
    connector_created_t: connector.created.T[A]
    f: F[[Exception], A]

    async def __call__(self) -> A:
        try:
            return await self.connector_created_t
        except Exception as exception:
            return await self.f(exception)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _UponErrorT[A]:
    f: F[[Exception], A]

    def __ror__(self, sender_created_t: sender.created.T[A], /) -> sender.created.T[A]:
        receiver_created_t: receiver.created.T[A, A] = receiver.creating.T().to_created_t(f=_a_identity_f)
        return sender.creating.T().to_created_t(
            f=_AUponErrorF(connector_created_t=sender_created_t | receiver_created_t, f=self.f),
        )


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[A](self, f: F[[Exception], A], /) -> _UponErrorT[A]:
        return _UponErrorT(f=f)
