__all__ = ['T']

import typing

from .. import cached, excepter, returner


class BaseACallerCreated[**Param, Ret](typing.Protocol):
    async def __call__(
        self,
        *param_args: Param.args,
        **param_kwargs: Param.kwargs,
    ) -> tuple[excepter.created.T[Param, Ret], returner.created.T[Param, Ret]] | cached.T[Param, Ret]: ...


type T[**Param, Ret] = BaseACallerCreated[Param, Ret]
