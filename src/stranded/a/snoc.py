__all__ = ['T']

import collections
import dataclasses
import typing

lazy from . import cons


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A, HasValue: bool = bool]:
    type Value[A_] = tuple[T.Init[A_], T.Last[A_]]
    _value_or_none: Value[A] | None

    type Init[A_] = T[A_, bool]
    @property
    def init[A_](self: T[A_, typing.Literal[True]]) -> Init[A_]:
        return typing.cast(T.Value[A_], self._value_or_none)[0]

    type Last[A_] = A_
    @property
    def last[A_](self: T[A_, typing.Literal[True]]) -> Last[A_]:
        return typing.cast(T.Value[A_], self._value_or_none)[1]

    __match_args__ = ('init', 'last',)

    def __add__(self, last: Last[A], /) -> T[A, typing.Literal[True]]:
        return T(_value_or_none=(self, last))

    def __iadd__(self, last: Last[A], /) -> T[A, typing.Literal[True]]:
        return self.__add__(last)

    def __iter__(self) -> collections.abc.Iterator[A]:
        return reversed(tuple(reversed(self)))

    def __radd__(self, a: A, /) -> T[A, typing.Literal[True]]:
        return self.__add__(a)

    def __reversed__(self) -> collections.abc.Iterator[A]:
        t = self.to_has_value()
        while t is not None:
            yield t.last
            t = t.init.to_has_value()

    @staticmethod
    def of() -> T[A, typing.Literal[False]]:
        return T(_value_or_none=None)

    @staticmethod
    def of_last(last: Last[A], /) -> T[A, typing.Literal[True]]:
        return T(_value_or_none=(T.of(), last))

    def to_cons_t(self) -> cons.T[A, HasValue]:
        cons_t: cons.T[A, bool] = cons.T.of()
        for last in reversed(self):
            cons_t += last
        return typing.cast(cons.T[A, HasValue], cons_t)

    def to_has_value(self) -> T[A, typing.Literal[True]] | None:
        return None if self._value_or_none is None else typing.cast(T[A, typing.Literal[True]], self)
