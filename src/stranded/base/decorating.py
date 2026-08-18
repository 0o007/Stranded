__all__ = ['T']

import dataclasses
import inspect
import typing

from . import asynchronous, decorated, decoratee, synchronous


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Decorating[StateT]:
    state: StateT

    def __call__[**ParamT, RetT](
        self,
        decoratee_t: decoratee.T[ParamT, RetT],
        /,
    ) -> decorated.T[ParamT, RetT, StateT]:
        match inspect.iscoroutinefunction(decoratee_t):
            case True:
                return decorated.T(decoratee_t=decoratee_t, state=self.state, synchrony_t=asynchronous.T())
            case False:
                return decorated.T(decoratee_t=decoratee_t, state=self.state, synchrony_t=synchronous.T())


T = Decorating
