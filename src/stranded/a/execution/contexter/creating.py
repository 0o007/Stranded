__all__ = ['T']

import dataclasses
import typing

from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t(self) -> created.T:
        return created.T()
