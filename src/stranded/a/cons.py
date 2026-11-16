__all__ = ['T']

import collections
import dataclasses
import typing

lazy from . import snoc


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    value: tuple[A, T[A]] | None = None

    def __bool__(self) -> bool:
        return self.value is not None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, T) and tuple(self) == tuple(other)

    def __hash__(self) -> int:
        return hash(tuple(self))

    def __iter__(self) -> collections.abc.Iterator[A]:
        t = self
        while t.value is not None:
            a, t = t.value
            yield a

    def __radd__(self, a: A, /) -> T[A]:
        return T(value=(a, self))

    def __repr__(self) -> str:
        a_tuple = tuple(self)
        return ''.join(f'T(value=({a!r}, ' for a in a_tuple) + 'T()' + '))' * len(a_tuple)

    def __reversed__(self) -> collections.abc.Iterator[A]:
        return reversed(tuple(self))

    def to_snoc_t(self) -> snoc.T[A]:
        snoc_t: snoc.T[A] = snoc.T()
        for a in self:
            snoc_t = snoc_t + a
        return snoc_t
