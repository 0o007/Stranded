__all__ = ['T']

import dataclasses
import functools

from .... import decoratee, excepter


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BasePopperCreatedAAExcept[**Param, Ret]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[Param, Ret]
    excepter_creating_a_t: excepter.creating.a.T
    partial_t: functools.partial[Ret]

    def __call__(self, ret: Ret, /) -> Ret:
        return ret

    def to_excepter_created_a_t(self) -> excepter.created.a.T[Param, Ret]:
        return self.excepter_creating_a_t.to_created_t(decoratee_a_call_t=self.decoratee_a_call_t)


T = BasePopperCreatedAAExcept
