__all__ = ['T']

import concurrent.futures
import dataclasses
import threading
import typing
import weakref

from .. import F
from . import subordinator


type _Key = tuple[tuple[typing.Hashable, ...], frozendict[str, typing.Hashable]]


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _SFunnelCached[**P, R]:
    future: concurrent.futures.Future[R]

    def __call__(self) -> R:
        return self.future.result()


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _SFunnelExcepterCreated[**P, R]:
    future: concurrent.futures.Future[R]
    future_by_key: dict[_Key, concurrent.futures.Future[R]]
    key: _Key
    lock: threading.Lock

    def __call__(self, *, base_exception: BaseException) -> bool:
        with self.lock:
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
class _SFunnelReturnerCreated[**P, R]:
    future: concurrent.futures.Future[R]
    future_by_key: dict[_Key, concurrent.futures.Future[R]]
    key: _Key
    lock: threading.Lock

    def __call__(self, *, r: R) -> None:
        with self.lock:
            if self.future_by_key.get(self.key) is self.future:
                del self.future_by_key[self.key]
        self.future.set_result(r)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SFunnelWrapperCreated[**P, R]:
    future_by_key: dict[_Key, concurrent.futures.Future[R]] = dataclasses.field(default_factory=dict)
    lock: threading.Lock = dataclasses.field(default_factory=threading.Lock)
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _SFunnelWrapperCreated[P, R]] = dataclasses.field(
        default_factory=weakref.WeakKeyDictionary,
    )

    def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_SFunnelExcepterCreated[P, R], _SFunnelReturnerCreated[P, R]] | _SFunnelCached[P, R]:
        key: _Key = (tuple(p_args), frozendict(p_kwargs))
        with self.lock:
            if (future := self.future_by_key.get(key)) is not None:
                return _SFunnelCached(future)
            future = self.future_by_key[key] = concurrent.futures.Future()
        return (
            _SFunnelExcepterCreated(future, self.future_by_key, key, self.lock),
            _SFunnelReturnerCreated(future, self.future_by_key, key, self.lock),
        )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _SFunnelWrapperCreated[P, R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(instance, _SFunnelWrapperCreated())
        return wrapper_created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SFunnelWrapperCreating:
    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _SFunnelWrapperCreated[P_, R_]:
        return _SFunnelWrapperCreated()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(wrapper_creating_t=_SFunnelWrapperCreating()).to_created_t(f=f)
