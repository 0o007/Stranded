__all__ = ['T']

import dataclasses

from .. import decoratee


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    decoratee_t: decoratee.T[P, R]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        ...
