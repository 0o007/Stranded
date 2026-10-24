__all__ = ['T']

import dataclasses

from . import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:

    def to_created_t(self) -> created.T:
        ...
