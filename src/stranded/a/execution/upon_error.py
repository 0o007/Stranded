__all__ = ['T']

import dataclasses

from .. import F
from . import coordinator, receiver


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AUponErrorCreated[**P, R]:
    f: F[P, R]
    g: F[[Exception], R]

    async def __call__(self, *p_args: P.args, **p_kwargs: P.kwargs) -> R:
        try:
            return await self.f(*p_args, **p_kwargs)
        except Exception as exception:
            return await self.g(exception)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[R]:
    f: F[[Exception], R]

    def to_created_t[**P](self, *, f: F[P, R]) -> F[P, R]:
        return _AUponErrorCreated(f=f, g=self.f)

    def __ror__[**P](self, f: F[P, R], /) -> coordinator.created.T[P, R]:
        return coordinator.created.T(f=self.to_created_t(f=f))

    def __or__[R_](self, receiver_creating_t: receiver.creating.T[R, R_], /) -> coordinator.creating.T[R, R_]:
        return coordinator.creating.T(receiver_creating_t=self) | receiver_creating_t
