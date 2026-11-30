__all__ = ['T']

import typing

from ... import F
from . import created


class T[**P, R](typing.Protocol):
    def to_created_t(
        self,
        f: F[P, R],
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> created.T[P, R]: ...
