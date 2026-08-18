__all__ = ['T']

import dataclasses
import typing

from . import decoratee


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Decorated[StateT, **ParamT, RetT]:
    decoratee_t: decoratee.T[ParamT, RetT]
    state: StateT

    def __call__(self, *args: ParamT.args, **kwargs: ParamT.kwargs) -> RetT:
        return self.decoratee_t(*args, **kwargs)


T = Decorated
