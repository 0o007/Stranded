__all__ = ['T']

import dataclasses
import types
import typing
import weakref

from .. import cached, caller, excepter, fn, returner


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class BaseASubordinatorCreated[**Param, Ret]:
    caller_creating_ts_tuple: tuple[caller.creating.T, ...]
    caller_created_ts_tuple: tuple[caller.created.T[Param, Ret], ...]
    caller_created_ts_tuple_by_instance: weakref.WeakKeyDictionary[object, tuple[caller.created.T[Param, Ret], ...]] = (
        dataclasses.field(default_factory=weakref.WeakKeyDictionary)
    )
    fn_t: fn.T[Param, Ret]

    async def __call__(self, *param_args: Param.args, **param_kwargs: Param.kwargs) -> Ret:
        excepter_t_returner_t_tuples: list[tuple[excepter.created.T[Param, Ret], returner.created.T[Param, Ret]]] = []
        cached_t: cached.T[Param, Ret] | None = None
        for caller_created_t in self.caller_created_ts_tuple:
            match await caller_created_t(*param_args, **param_kwargs):
                case (excepter_t, returner_t):
                    excepter_t_returner_t_tuples.append((excepter_t, returner_t))
                case cached_t:
                    break
        try:
            ret = await self.fn_t(*param_args, **param_kwargs) if cached_t is None else await cached_t()
        except BaseException as base_exception:
            for excepter_t, _ in excepter_t_returner_t_tuples:
                await excepter_t(base_exception=base_exception)
            raise
        else:
            for _, returner_t in excepter_t_returner_t_tuples:
                await returner_t(ret=ret)
            return ret

    @typing.overload
    def __get__(self, instance: None, owner: type[object] | None = None) -> typing.Self: ...

    @typing.overload
    def __get__[Instance, **BoundParam](
        self: BaseASubordinatorCreated[typing.Concatenate[Instance, BoundParam], Ret],
        instance: Instance,
        owner: type[object] | None = None,
    ) -> BaseASubordinatorCreated[BoundParam, Ret]: ...

    def __get__(self, instance: object, owner: type[object] | None = None) -> BaseASubordinatorCreated[..., Ret]:
        if instance is None:
            return self
        if (caller_created_ts_tuple := self.caller_created_ts_tuple_by_instance.get(instance)) is None:
            caller_created_ts_tuple = self.caller_created_ts_tuple_by_instance.setdefault(
                instance,
                tuple(caller_creating_t.to_created_t(fn_t=self.fn_t) for caller_creating_t in self.caller_creating_ts_tuple),
            )
        return dataclasses.replace(
            self,
            caller_created_ts_tuple=caller_created_ts_tuple,
            fn_t=typing.cast(fn.T[Param, Ret], types.MethodType(self.fn_t, instance)),
        )


T = BaseASubordinatorCreated
