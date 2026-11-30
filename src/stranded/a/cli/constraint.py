__all__ = ['T']

import dataclasses
import typing


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    _assert: typing.Callable[[A], bool]
