__all__ = ['T']

import typing

from .. import fn
from . import created


class BaseACallerCreating(typing.Protocol):
    def to_created_t[**Param, Ret](self, *, fn_t: fn.T[Param, Ret]) -> created.T[Param, Ret]: ...


type T = BaseACallerCreating
