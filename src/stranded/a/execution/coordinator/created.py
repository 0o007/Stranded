__all__ = ['T']

import collections
import dataclasses
import typing

from ... import F
from .. import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, B]:
    type Value[A_, B_] = tuple[T[A_, object], T[object, B_]] | F[[A_], B_]
    value: Value[A, B]

    def __iter__(self) -> collections.abc.Iterator[F[[object], object]]:
        stack: list[T[object, object] | T.Value[object, object]] = [typing.cast(T[object, object], self)]
        while stack:
            match stack.pop():
                case T() as t:
                    stack.append(t.value)
                case (l_t, r_t):
                    stack += [r_t, l_t]
                case f:
                    yield f

    def __or__[A_](self, t: T[B, A_], /) -> T[A, A_]:
        return T(value=(typing.cast(T[A, object], self), typing.cast(T[object, A_], t)))

    def __ror__(
        self,
        sender_created_t: sender.created.T[A],
        /,
    ) -> sender.created.T[B]:
        sender_created_t_ = typing.cast(sender.created.T[object], sender_created_t)
        for f in self:
            sender_created_t_ = sender_created_t_.with_f(f)
        return typing.cast(sender.created.T[B], sender_created_t_)
