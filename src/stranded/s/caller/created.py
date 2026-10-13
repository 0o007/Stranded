__all__ = ['T']

import typing

from .. import cached, excepter, returner


class BaseSCallerCreated[**Param, Ret](typing.Protocol):
    def __call__(
        self,
        *param_args: Param.args,
        **param_kwargs: Param.kwargs,
    ) -> tuple[excepter.created.T[Param, Ret], returner.created.T[Param, Ret]] | cached.T[Param, Ret]: ...


type T[**Param, Ret] = BaseSCallerCreated[Param, Ret]
