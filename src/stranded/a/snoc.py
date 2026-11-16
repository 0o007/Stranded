__all__ = ['T']

import collections
import dataclasses
import typing

lazy from . import cons


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    value: tuple[T[A], A] | None = None

    def __add__(self, a: A, /) -> T[A]:
        return T(value=(self, a))

    def __bool__(self) -> bool:
        return self.value is not None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, T) and tuple(reversed(self)) == tuple(reversed(other))

    def __hash__(self) -> int:
        return hash(tuple(reversed(self)))

    def __iter__(self) -> collections.abc.Iterator[A]:
        return reversed(tuple(reversed(self)))

    def __repr__(self) -> str:
        a_tuple = tuple(self)
        return 'T(value=(' * len(a_tuple) + 'T()' + ''.join(f', {a!r}))' for a in a_tuple)

    def __reversed__(self) -> collections.abc.Iterator[A]:
        t = self
        while t.value is not None:
            t, a = t.value
            yield a

    def to_cons_t(self) -> cons.T[A]:
        cons_t: cons.T[A] = cons.T()
        for a in reversed(self):
            cons_t = a + cons_t
        return cons_t
