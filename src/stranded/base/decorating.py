__all__ = ['T']

import dataclasses
import typing

from . import decorated, decoratee


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Decorating[StateT]:
    state: StateT

    @typing.overload
    def __call__[**ParamT, RetT](
        self,
        decoratee_t: decoratee.T[ParamT, typing.Awaitable[RetT]],
        /,
    ) -> decorated.T[StateT, ParamT, typing.Awaitable[RetT]]: ...
    @typing.overload
    def __call__[**ParamT, RetT](
        self,
        decoratee_t: decoratee.T[ParamT, RetT],
        /,
    ) -> decorated.T[StateT, ParamT, RetT]: ...
    def __call__[**ParamT, RetT](
        self,
        decoratee_t: decoratee.T[ParamT, RetT],
        /,
    ) -> decorated.T[StateT, ParamT, RetT]:
        return decorated.T(decoratee_t=decoratee_t, state=self.state)


T = Decorating
