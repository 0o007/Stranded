__all__ = ['T']

import dataclasses

from ... import decoratee
from .. import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:

    def to_created_t[**P, R](self, *, decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[P, R]) -> created.a.T[P, R]:
        ...
