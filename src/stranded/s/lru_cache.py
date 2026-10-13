__all__ = ['LruCache', 'T']

import collections
import concurrent.futures
import contextlib
import dataclasses
import itertools
import sys
import threading
import typing
import weakref

from . import fn, subordinator


type _FutureByKey = collections.OrderedDict[_Key, typing.Any]


@typing.final
class _Ref[Referent](weakref.ref[Referent]):
    __slots__ = ('future_by_key_ref', 'key')

    future_by_key_ref: weakref.ref[_FutureByKey] | None
    key: _Key | None

    def __new__(cls, referent: Referent) -> typing.Self:
        return super().__new__(cls, referent, cls._discard)

    def __init__(self, referent: Referent) -> None:
        super().__init__(referent, type(self)._discard)  # type: ignore[call-arg]
        self.future_by_key_ref = None
        self.key = None
        hash(self)

    def _discard(self) -> None:
        if (future_by_key_ref := self.future_by_key_ref) is None or (key := self.key) is None:
            return
        if (future_by_key := future_by_key_ref()) is not None:
            future_by_key.pop(key, None)

    def bind(self, future_by_key_ref: weakref.ref[_FutureByKey], key: _Key) -> None:
        self.future_by_key_ref = future_by_key_ref
        self.key = key


def _create_ref(value: typing.Any) -> typing.Hashable:
    if not type(value).__weakrefoffset__:
        return typing.cast(typing.Hashable, value)
    try:
        return _Ref(value)
    except TypeError:
        return typing.cast(typing.Hashable, value)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _Key:
    args: tuple[typing.Hashable, ...]
    kwargs: frozendict[str, typing.Hashable]
    hash_value: int = dataclasses.field(compare=False, repr=False)

    @classmethod
    def create(cls, *args: typing.Any, **kwargs: typing.Any) -> typing.Self:
        ref_args = tuple(_create_ref(arg) for arg in args)
        ref_kwargs = frozendict((name, _create_ref(value)) for name, value in kwargs.items())
        return cls(args=ref_args, kwargs=ref_kwargs, hash_value=hash((ref_args, ref_kwargs)))

    def __hash__(self) -> int:
        return self.hash_value

    @property
    def refs(self) -> typing.Iterator[_Ref[typing.Any]]:
        return (
            value
            for value in itertools.chain(self.args, self.kwargs.values())
            if isinstance(value, _Ref)
        )

    def bind(self, future_by_key: _FutureByKey) -> None:
        future_by_key_ref = weakref.ref(future_by_key)
        for ref in self.refs:
            ref.bind(future_by_key_ref, self)


@dataclasses.dataclass(frozen=True, slots=True)
class _LruCacheCached[**Param, Ret]:
    future: concurrent.futures.Future[Ret]

    def __call__(self) -> Ret:
        return self.future.result()


@dataclasses.dataclass(frozen=True, slots=True)
class _LruCacheExcepterCreated[**Param, Ret]:
    future: concurrent.futures.Future[Ret]
    future_by_key: collections.OrderedDict[_Key, concurrent.futures.Future[Ret]]
    key: _Key
    lock: threading.Lock

    def __call__(self, *, base_exception: BaseException) -> None:
        match base_exception:
            case Exception():
                self.future.set_exception(base_exception)
            case _:
                with self.lock:
                    if self.future_by_key.get(self.key) is self.future:
                        del self.future_by_key[self.key]
                self.future.cancel()


@dataclasses.dataclass(frozen=True, slots=True)
class _LruCacheReturnerCreated[**Param, Ret]:
    future: concurrent.futures.Future[Ret]

    def __call__(self, *, ret: Ret) -> None:
        self.future.set_result(ret)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _LruCacheCallerCreated[**Param, Ret]:
    fn_t: fn.T[Param, Ret]
    size: int
    future_by_key: collections.OrderedDict[_Key, concurrent.futures.Future[Ret]] = dataclasses.field(
        default_factory=collections.OrderedDict,
    )
    lock: threading.Lock = dataclasses.field(default_factory=threading.Lock)

    def __call__(
        self,
        *param_args: Param.args,
        **param_kwargs: Param.kwargs,
    ) -> tuple[_LruCacheExcepterCreated[Param, Ret], _LruCacheReturnerCreated[Param, Ret]] | _LruCacheCached[Param, Ret]:
        key = _Key.create(*param_args, **param_kwargs)
        with self.lock:
            if (future := self.future_by_key.get(key)) is not None:
                with contextlib.suppress(KeyError):
                    self.future_by_key.move_to_end(key)
                return _LruCacheCached(future)
            while self.future_by_key and self.size <= len(self.future_by_key):
                self.future_by_key.popitem(last=False)
            future = concurrent.futures.Future()
            self.future_by_key[key] = future
            key.bind(self.future_by_key)
        return _LruCacheExcepterCreated(future, self.future_by_key, key, self.lock), _LruCacheReturnerCreated(future)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _LruCacheCallerCreating:
    size: int

    def to_created_t[**Param, Ret](self, *, fn_t: fn.T[Param, Ret]) -> _LruCacheCallerCreated[Param, Ret]:
        return _LruCacheCallerCreated(fn_t=fn_t, size=self.size)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class LruCache:
    size: int = sys.maxsize

    def __call__[**Param, Ret](self, fn_t: fn.T[Param, Ret], /) -> fn.T[Param, Ret]:
        return subordinator.creating.T(
            caller_creating_t=_LruCacheCallerCreating(size=self.size),
        ).to_created_t(created_t_or_fn_t=fn_t)


T = LruCache
