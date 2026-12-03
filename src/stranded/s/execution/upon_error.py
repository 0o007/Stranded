__all__ = ['T']

import dataclasses
import typing

from .. import F
from . import coordinator, errorer


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    @typing.overload
    def __call__[A_](self, f: F[[Exception], A_], /) -> coordinator.T[Exception, A_]: ...
    @typing.overload
    def __call__[A_: Exception, B_](self, f: F[[A_], B_], /, *, a_type: type[A_]) -> coordinator.T[Exception, B_]: ...
    def __call__[A_: Exception, B_](
        self,
        f: F[[A_], B_],
        /,
        *,
        a_type: type[A_] | None = None,
    ) -> coordinator.T[Exception, B_]:
        if a_type is None:
            a_type = typing.cast(type[A_], Exception)
        return coordinator.T.of_errorer_t(errorer.T(a_type=a_type, f=f))
