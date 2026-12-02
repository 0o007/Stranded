__all__ = ['T']

import asyncio
import dataclasses
import typing
import weakref

from .. import F
from . import subordinator


type _Key = tuple[tuple[typing.Hashable, ...], frozendict[str, typing.Hashable]]


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _AFunnelCached[**P, R]:
    future: asyncio.Future[R]

    async def __call__(self) -> R:
        return await asyncio.shield(self.future)


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _AFunnelExcepterCreated[**P, R]:
    future: asyncio.Future[R]
    future_by_key: dict[_Key, asyncio.Future[R]]
    key: _Key

    async def __call__(self, *, base_exception: BaseException) -> bool:
        if self.future_by_key.get(self.key) is self.future:
            del self.future_by_key[self.key]
        match base_exception:
            case Exception():
                self.future.set_exception(base_exception)
            case _:
                self.future.cancel()
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _AFunnelReturnerCreated[**P, R]:
    future: asyncio.Future[R]
    future_by_key: dict[_Key, asyncio.Future[R]]
    key: _Key

    async def __call__(self, *, r: R) -> None:
        if self.future_by_key.get(self.key) is self.future:
            del self.future_by_key[self.key]
        self.future.set_result(r)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AFunnelWrapperCreated[**P, R]:
    future_by_key: dict[_Key, asyncio.Future[R]] = dataclasses.field(default_factory=dict)
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _AFunnelWrapperCreated[P, R]] = dataclasses.field(
        default_factory=weakref.WeakKeyDictionary,
    )

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_AFunnelExcepterCreated[P, R], _AFunnelReturnerCreated[P, R]] | _AFunnelCached[P, R]:
        key: _Key = (tuple(p_args), frozendict(p_kwargs))
        if (future := self.future_by_key.get(key)) is not None:
            return _AFunnelCached(future)
        future = self.future_by_key[key] = typing.cast(asyncio.Future[R], asyncio.get_running_loop().create_future())
        return (
            _AFunnelExcepterCreated(future, self.future_by_key, key),
            _AFunnelReturnerCreated(future, self.future_by_key, key),
        )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _AFunnelWrapperCreated[P, R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(instance, _AFunnelWrapperCreated())
        return wrapper_created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AFunnelWrapperCreating:
    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _AFunnelWrapperCreated[P_, R_]:
        return _AFunnelWrapperCreated()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(wrapper_creating_t=_AFunnelWrapperCreating()).to_created_t(f=f)
