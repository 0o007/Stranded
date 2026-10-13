__all__ = ['T']

import dataclasses

from ... import decoratee


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BaseExcepterCreatedA[**Param, Ret]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[Param, Ret]

    async def __call__(self, *, base_exception: BaseException) -> None:
        ...


T = BaseExcepterCreatedA
