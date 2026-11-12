__all__ = ['T']

import dataclasses
import typing

from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t[A_](self, *, value: created.T.Value[A_]) -> created.T[A_]:
        return created.T(value=value)
