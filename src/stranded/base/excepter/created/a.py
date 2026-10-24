__all__ = ['T']

import dataclasses

from ... import decoratee


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    decoratee_a_call_t: stranded.base.a.decoratee.a_call.T[P, R]

    async def __call__(self, *, base_exception: BaseException) -> None:
        ...
