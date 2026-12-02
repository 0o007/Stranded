__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import command


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[**P_, R_](self, f: F[P_, R_], /) -> command.T[R_]:
        return command.T.of_f(f)
