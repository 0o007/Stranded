__all__ = ['T']

import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class T[A]:
    fs_tuple: tuple[F[[], A], ...]

    def __call__(self) -> tuple[A, ...]:
        return tuple(f() for f in self.fs_tuple)
