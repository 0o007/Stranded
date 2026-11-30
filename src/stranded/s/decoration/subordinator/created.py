__all__ = ['T']

import dataclasses
import types
import typing
import weakref

from ... import F
from .. import excepter, returner, wrapper


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    wrapper_creating_ts_tuple: tuple[wrapper.creating.T, ...]
    wrapper_created_ts_tuple: tuple[wrapper.created.T[P, R], ...]
    wrapper_created_ts_tuple_by_instance: weakref.WeakKeyDictionary[object, tuple[wrapper.created.T[P, R], ...]] = (
        dataclasses.field(default_factory=weakref.WeakKeyDictionary)
    )
    f: F[P, R]

    def __call__(self, *p_args: P.args, **p_kwargs: P.kwargs) -> R:
        excepter_t_returner_t_tuples: list[tuple[excepter.created.T[P, R], returner.created.T[P, R]]] = []
        f: F[[], R] | None = None
        for wrapper_created_t in self.wrapper_created_ts_tuple:
            match wrapper_created_t(*p_args, **p_kwargs):
                case (excepter_t, returner_t):
                    excepter_t_returner_t_tuples.append((excepter_t, returner_t))
                case f:
                    break
        try:
            r = self.f(*p_args, **p_kwargs) if f is None else f()
        except BaseException as base_exception:
            for excepter_t, _ in excepter_t_returner_t_tuples:
                excepter_t(base_exception=base_exception)
            raise
        else:
            for _, returner_t in excepter_t_returner_t_tuples:
                returner_t(r=r)
            return r

    @typing.overload
    def __get__(self, instance: None, owner: type[object] | None = None) -> typing.Self: ...

    @typing.overload
    def __get__[Instance, **BoundP](
        self: T[typing.Concatenate[Instance, BoundP], R],
        instance: Instance,
        owner: type[object] | None = None,
    ) -> T[BoundP, R]: ...

    def __get__(self, instance: object, owner: type[object] | None = None) -> T[..., R]:
        if instance is None:
            return self
        if (wrapper_created_ts_tuple := self.wrapper_created_ts_tuple_by_instance.get(instance)) is None:
            wrapper_created_ts_tuple = self.wrapper_created_ts_tuple_by_instance.setdefault(
                instance,
                tuple(wrapper_creating_t.to_created_t(f=self.f) for wrapper_creating_t in self.wrapper_creating_ts_tuple),
            )
        return dataclasses.replace(
            self,
            wrapper_created_ts_tuple=wrapper_created_ts_tuple,
            f=typing.cast(F[P, R], types.MethodType(self.f, instance)),
        )
