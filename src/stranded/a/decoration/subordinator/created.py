__all__ = ['T']

import dataclasses
import types
import typing

from ... import F
from .. import excepter, returner, wrapper


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    wrapper_created_ts_tuple: tuple[wrapper.created.T[P, R], ...]
    f: F[P, R]

    async def __call__(self, *p_args: P.args, **p_kwargs: P.kwargs) -> R:
        excepter_t_returner_t_tuples: list[tuple[excepter.created.T[P, R], returner.created.T[P, R]]] = []
        while True:
            base_exception: BaseException | None = None
            try:
                f: F[[], R] | None = None
                for wrapper_created_t in self.wrapper_created_ts_tuple[len(excepter_t_returner_t_tuples):]:
                    match await wrapper_created_t(*p_args, **p_kwargs):
                        case (excepter_t, returner_t):
                            excepter_t_returner_t_tuples.append((excepter_t, returner_t))
                        case f:
                            break
                r = await (self.f(*p_args, **p_kwargs) if f is None else f())
            except BaseException as base_exception_:
                base_exception = base_exception_
            while excepter_t_returner_t_tuples:
                excepter_t, returner_t = excepter_t_returner_t_tuples.pop()
                try:
                    if base_exception is None:
                        await returner_t(r=r)
                    elif await excepter_t(base_exception=base_exception):
                        excepter_t_returner_t_tuples.append((excepter_t, returner_t))
                        break
                except BaseException as base_exception_:
                    base_exception = base_exception_
            else:
                if base_exception is not None:
                    raise base_exception
                return r

    def __getattr__(self, name: str) -> object:
        match name:
            case '__wrapped__':
                return self.f
            case '__name__' | '__qualname__':
                return typing.cast(object, getattr(self.f, name))
        raise AttributeError(name)

    @typing.overload
    def __get__(self, instance: None, owner: type[object] | None = None) -> typing.Self: ...

    @typing.overload
    def __get__[Instance, **BoundP](
        self: T[typing.Concatenate[Instance, BoundP], R],
        instance: Instance,
        owner: type[object] | None = None,
    ) -> T[BoundP, R]: ...

    def __get__[**BoundP](
        self,
        instance: object,
        owner: type[object] | None = None,
    ) -> typing.Self | T[BoundP, R]:
        if instance is None:
            return self
        wrapper_created_ts_tuple = tuple(
            wrapper_created_t.__get__(instance, owner) for wrapper_created_t in self.wrapper_created_ts_tuple
        )
        return T(
            wrapper_created_ts_tuple=typing.cast(tuple[wrapper.created.T[BoundP, R], ...], wrapper_created_ts_tuple),
            f=typing.cast(F[BoundP, R], types.MethodType(self.f, instance)),
        )
