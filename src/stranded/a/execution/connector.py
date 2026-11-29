__all__ = ['T']

import asyncio
import collections
import dataclasses
import typing

from .. import F
from . import receiver, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    f: F[[], object]
    receiver_t: receiver.T[object, A]

    def __await__(self) -> collections.abc.Generator[object, None, A]:
        f, receiver_t = self.f, self.receiver_t
        while True:
            try:
                a = yield from typing.cast(collections.abc.Generator[object, None, object], f().__await__())
            except asyncio.CancelledError as cancelled_error:
                if (f_receiver_t_tuple := receiver_t.set_stopped(cancelled_error)) is None:
                    raise
            except Exception as exception:
                if (f_receiver_t_tuple := receiver_t.set_error(exception)) is None:
                    raise
            else:
                if (f_receiver_t_tuple := receiver_t.set_value(a)) is None:
                    return typing.cast(A, a)
            f, receiver_t = f_receiver_t_tuple

    @staticmethod
    def of_sender_t[A_](sender_t: sender.T[A_], /) -> T[A_]:
        return sender_t | receiver.T[A_, A_].of()
