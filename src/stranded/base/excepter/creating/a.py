__all__ = ['T']

import dataclasses

from ... import decoratee
from .. import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BaseExcepterCreatingA:

    def to_created_t[**Param, Ret](self, *, decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[Param, Ret]) -> created.a.T[Param, Ret]:
        ...


T = BaseExcepterCreatingA