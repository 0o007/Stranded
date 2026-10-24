__all__ = ['T']

import dataclasses
import functools

from .... import decoratee, excepter


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[P, R]
    excepter_creating_a_t: excepter.creating.a.T
    partial_t: functools.partial[R]

    def __call__(self, r: R, /) -> R:
        return r

    def to_excepter_created_a_t(self) -> excepter.created.a.T[P, R]:
        return self.excepter_creating_a_t.to_created_t(decoratee_a_call_t=self.decoratee_a_call_t)
