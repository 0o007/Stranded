__all__ = ['T']

import collections
import dataclasses
import typing

from . import state

lazy from . import snoc


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, State: state.T = state.T]:
    type Value[A_] = tuple[T.Head[A_], T.Tail[A_]]
    value_or_none: Value[A] | None

    type Head[A_] = A_
    @property
    def head[A_](self: T[A_, state.non_empty.T]) -> Head[A_]:
        return typing.cast(T.Value[A_], self.value_or_none)[0]

    type Tail[A_] = T[A_]
    @property
    def tail[A_](self: T[A_, state.non_empty.T]) -> Tail[A_]:
        return typing.cast(T.Value[A_], self.value_or_none)[1]

    __match_args__ = ('head', 'tail',)

    def __add__(self, head: Head[A], /) -> T[A, state.non_empty.T]:
        return T(value_or_none=(head, self))

    def __iadd__(self, head: Head[A], /) -> T[A, state.non_empty.T]:
        return self.__add__(head)

    def __iter__(self) -> collections.abc.Iterator[A]:
        t = self.to_non_empty_or_none()
        while t is not None:
            yield t.head
            t = t.tail.to_non_empty_or_none()

    def __radd__(self, head: Head[A], /) -> T[A, state.non_empty.T]:
        return self.__add__(head)

    def __reversed__(self) -> collections.abc.Iterator[A]:
        return reversed(tuple(self))

    @staticmethod
    def of() -> T[A, state.empty.T]:
        return T(value_or_none=None)

    @staticmethod
    def of_head(head: Head[A], /) -> T[A, state.non_empty.T]:
        return T(value_or_none=(head, T.of()))

    def to_snoc_t(self) -> snoc.T[A, State]:
        snoc_t: snoc.T[A] = snoc.T.of()
        for head in self:
            snoc_t += head
        return typing.cast(snoc.T[A, State], snoc_t)

    def to_non_empty_or_none(self) -> T[A, state.non_empty.T] | None:
        return None if self.value_or_none is None else typing.cast(T[A, state.non_empty.T], self)
