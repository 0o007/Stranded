__all__ = ['T']

import dataclasses

from .. import caller, F
from . import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    caller_creating_t: caller.creating.T

    def to_created_t[**P, R](
        self,
        *,
        created_t_or_f: created.T[P, R] | F[P, R],
    ) -> created.T[P, R]:
        match created_t_or_f:
            case created.T() as created_t:
                return created.T(
                    caller_creating_ts_tuple=(self.caller_creating_t, *created_t.caller_creating_ts_tuple),
                    caller_created_ts_tuple=(
                        self.caller_creating_t.to_created_t(f=created_t.f),
                        *created_t.caller_created_ts_tuple,
                    ),
                    f=created_t.f,
                )
            case f:
                return created.T(
                    caller_creating_ts_tuple=(self.caller_creating_t,),
                    caller_created_ts_tuple=(self.caller_creating_t.to_created_t(f=f),),
                    f=f,
                )
