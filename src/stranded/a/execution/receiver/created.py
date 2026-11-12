__all__ = ['T']

import collections
import dataclasses
import typing

from ... import F
from .. import connector, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    type Value[A_, B_] = tuple[F[[A_], object], T[object, B_]] | F[[A_], B_]
    value: Value[A, B]

    def __iter__(self) -> collections.abc.Iterator[F[[object], object]]:
        t = self
        while isinstance(t.value, tuple):
            f, t = t.value
            yield typing.cast(F[[object], object], f)
        yield typing.cast(F[[object], object], t.value)

    def __ror__(self, sender_created_t: sender.created.T[A], /) -> connector.created.T[B]:
        sender_created_t_ = typing.cast(sender.created.T[object], sender_created_t)
        t = typing.cast(T[object, object], self)
        while isinstance(value := sender_created_t_.value, tuple):
            sender_created_t_, f = value
            t = t.with_f(f)
        return connector.creating.T().to_created_t(value=typing.cast(connector.created.T.Value[B], (value, *t)))

    def with_f[A_](self, f: F[[A_], A]) -> T[A_, B]:
        return T(value=(f, typing.cast(T[object, B], self)))
