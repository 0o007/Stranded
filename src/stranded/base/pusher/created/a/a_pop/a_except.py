__all__ = ['T']

import dataclasses

from ..... import decoratee, popper


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BasePusherCreatedAAPopAExcept[**Param, Ret]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[Param, Ret]
    popper_creating_a_a_except_t: popper.creating.a.a_except.T[Param, Ret]

    async def to_popper_created_a_a_except_t(
        self,
        *param_args: Param.args,
        **param_kwargs: Param.kwargs,
    ) -> popper.created.a.a_except.T[Param, Ret]:
        ...


T = BasePusherCreatedAAPopAExcept
