__all__ = ['T']

import typing


class T[**P, R](typing.Protocol):
    __doc__: str
    __name__: str
    __module__: str

    def __call__(self, *p_args: P.args, **p_kwargs: P.kwargs) -> R: ...
