__all__ = ['T']

import dataclasses
import typing

from . import decoratee, synchrony


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Decorated[**ParamT, RetT, StateT]:
    decoratee_t: decoratee.T[ParamT, RetT]
    state: StateT
    synchrony_t: synchrony.T

    def __call__(self, *args: ParamT.args, **kwargs: ParamT.kwargs) -> RetT:
        return self.decoratee_t(*args, **kwargs)


T = Decorated
