__all__ = ['T']

import dataclasses
import typing

from ... import F
from .. import wrapper
from . import created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    wrapper_creating_t: wrapper.creating.T

    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> created.T[P_, R_]:
        match f:
            case created.T() as created_t:
                return created.T(
                    wrapper_created_ts_tuple=(
                        self.wrapper_creating_t.to_created_t(f=created_t.f),
                        *created_t.wrapper_created_ts_tuple,
                    ),
                    f=created_t.f,
                )
            case f:
                return created.T(wrapper_created_ts_tuple=(self.wrapper_creating_t.to_created_t(f=f),), f=f)
