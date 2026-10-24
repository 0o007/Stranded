__all__ = ['T']

import dataclasses

from ..... import decoratee, popper


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[P, R]
    popper_creating_a_a_except_t: popper.creating.a.a_except.T[P, R]

    async def to_popper_created_a_a_except_t(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> popper.created.a.a_except.T[P, R]:
        ...
