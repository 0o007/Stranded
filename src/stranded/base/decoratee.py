__all__ = ['T']

import typing


class Decoratee[**ParamT, RetT](typing.Protocol):
    __doc__: str | None
    __module__: str
    __name__: str
    __qualname__: str

    def __call__(self, *args: ParamT.args, **kwargs: ParamT.kwargs) -> RetT: ...


T = Decoratee
