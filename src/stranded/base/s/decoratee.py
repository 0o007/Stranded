__all__ = ['T']

import typing


class BaseSDecoratee[**Param, Ret](typing.Protocol):
    __doc__: str
    __name__: str
    __module__: str

    def __call__(self, *param_args: Param.args, **param_kwargs: Param.kwargs) -> Ret: ...


type T[**Param, Ret] = BaseSDecoratee[Param, Ret]
