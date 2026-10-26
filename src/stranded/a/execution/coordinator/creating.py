__all__ = ['T']

import dataclasses
import typing

from ... import F
from . import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def to_created_t[**P, M, R](
        self,
        *,
        fs_tuple: (
            tuple[F[P, M], F[[M], R]]
            | tuple[F[P, object], *tuple[F[[object], object], ...], F[[object], M], F[[M], R]]
        ),
    ) -> created.T[P, R]:
        first_f, *middle_fs, last_f = fs_tuple
        return created.T(
            fs_tuple=(
                first_f.fs_tuple[0] if isinstance(first_f, created.T) else first_f,
                *tuple([
                    *(first_f.fs_tuple[1:] if isinstance(first_f, created.T) else ()),
                    *middle_fs,
                    *(last_f.fs_tuple[:-1] if isinstance(last_f, created.T) else ()),
                ]),
                last_f.fs_tuple[-1] if isinstance(last_f, created.T) else typing.cast(F[[object], R], last_f),
            )
        )
