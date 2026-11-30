__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import command


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[**P, R](self, f: F[P, R], /) -> command.T[R]:
        return command.T.of_f(f)
