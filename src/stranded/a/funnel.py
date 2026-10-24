__all__ = ['T']

import asyncio
import dataclasses
import typing
import weakref

from . import F, subordinator


type _Key = tuple[tuple[typing.Hashable, ...], frozendict[str, typing.Hashable]]


@dataclasses.dataclass(frozen=True, slots=True)
class _AFunnelCached[**P, R]:
    future: asyncio.Future[R]

    async def __call__(self) -> R:
        return await asyncio.shield(self.future)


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


@dataclasses.dataclass(frozen=True, slots=True)
class _AFunnelReturnerCreated[**P, R]:
    future: asyncio.Future[R]
    future_by_key: dict[_Key, asyncio.Future[R]]
    key: _Key

    async def __call__(self, *, r: R) -> None:
        if self.future_by_key.get(self.key) is self.future:
            del self.future_by_key[self.key]
        self.future.set_result(r)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AFunnelCallerCreated[**P, R]:
    future_by_key: dict[_Key, asyncio.Future[R]] = dataclasses.field(default_factory=dict)
    caller_created_by_instance: weakref.WeakKeyDictionary[object, _AFunnelCallerCreated[..., R]] = dataclasses.field(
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
        future = self.future_by_key[key] = asyncio.get_running_loop().create_future()
        return (
            _AFunnelExcepterCreated(future, self.future_by_key, key),
            _AFunnelReturnerCreated(future, self.future_by_key, key),
        )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _AFunnelCallerCreated[..., R]:
        if (caller_created := self.caller_created_by_instance.get(instance)) is None:
            caller_created = self.caller_created_by_instance.setdefault(instance, _AFunnelCallerCreated())
        return caller_created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AFunnelCallerCreating:
    def to_created_t[**P, R](self, *, f: F[P, R]) -> _AFunnelCallerCreated[P, R]:
        return _AFunnelCallerCreated()


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(caller_creating_t=_AFunnelCallerCreating()).to_created_t(f=f)
