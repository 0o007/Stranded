__all__ = ['T']

import dataclasses

from .... import decoratee
from ... import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BasePopperCreatingAAExcept:

    def to_created_t[**Param, Ret](self, decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[Param, Ret]) -> created.a.a_except.T[Param, Ret]:
        return created.a.a_except.T(decoratee_a_call_t=decoratee_a_call_t)


T = BasePopperCreatingAAExcept
