__all__ = ['T']

import dataclasses

from .. import caller, fn
from . import created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BaseSSubordinatorCreating:
    caller_creating_t: caller.creating.T

    def to_created_t[**Param, Ret](
        self,
        *,
        created_t_or_fn_t: created.T[Param, Ret] | fn.T[Param, Ret],
    ) -> created.T[Param, Ret]:
        match created_t_or_fn_t:
            case created.T() as created_t:
                return created.T(
                    caller_creating_ts_tuple=(self.caller_creating_t, *created_t.caller_creating_ts_tuple),
                    caller_created_ts_tuple=(
                        self.caller_creating_t.to_created_t(fn_t=created_t.fn_t),
                        *created_t.caller_created_ts_tuple,
                    ),
                    fn_t=created_t.fn_t,
                )
            case fn_t:
                return created.T(
                    caller_creating_ts_tuple=(self.caller_creating_t,),
                    caller_created_ts_tuple=(self.caller_creating_t.to_created_t(fn_t=fn_t),),
                    fn_t=fn_t,
                )


T = BaseSSubordinatorCreating
