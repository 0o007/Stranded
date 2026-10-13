__all__ = ['T']

import dataclasses

from .. import decoratee


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BaseCoordinatorCreated[**Param, Ret]:
    decoratee_t: decoratee.T[Param, Ret]

    def __call__(self, *args: Param.args, **kwargs: Param.kwargs) -> Ret:
        ...


T = BaseCoordinatorCreated
