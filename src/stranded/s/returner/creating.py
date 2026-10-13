__all__ = ['T']

import typing

from .. import fn
from . import created


class BaseSReturnerCreating[**Param, Ret](typing.Protocol):
    def to_created_t(
        self,
        fn_t: fn.T[Param, Ret],
        *param_args: Param.args,
        **param_kwargs: Param.kwargs,
    ) -> created.T[Param, Ret]: ...


type T[**Param, Ret] = BaseSReturnerCreating[Param, Ret]
