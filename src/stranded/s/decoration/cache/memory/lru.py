__all__ = ['T']

import collections
import concurrent.futures
import contextlib
import dataclasses
import itertools
import sys
import threading
import typing
import weakref

from .... import F
from ... import subordinator


type _FutureByKey = collections.OrderedDict[_SCacheMemoryLruKey, object]


@typing.final
class _SCacheMemoryLruRef(weakref.ref[object]):
    __slots__ = ('future_by_key_ref', 'key')

    future_by_key_ref: weakref.ref[_FutureByKey] | None
    key: _SCacheMemoryLruKey | None

    def __new__(cls, referent: object) -> typing.Self:
        return super().__new__(cls, referent, cls._discard)

    def __init__(self, referent: object) -> None:
        super().__init__(referent, type(self)._discard)  # type: ignore[call-arg]
        self.future_by_key_ref = None
        self.key = None
        hash(self)

    def _discard(self) -> None:
        if (future_by_key_ref := self.future_by_key_ref) is None or (key := self.key) is None:
            return
        if (future_by_key := future_by_key_ref()) is not None:
            future_by_key.pop(key, None)

    def bind(self, future_by_key_ref: weakref.ref[_FutureByKey], key: _SCacheMemoryLruKey) -> None:
        self.future_by_key_ref = future_by_key_ref
        self.key = key


def _create_ref(value: object) -> typing.Hashable:
    if not type(value).__weakrefoffset__:
        return value
    try:
        return _SCacheMemoryLruRef(value)
    except TypeError:
        return value


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SCacheMemoryLruKey:
    args: tuple[typing.Hashable, ...]
    kwargs: frozendict[str, typing.Hashable]
    hash_value: int = dataclasses.field(compare=False, repr=False)

    @classmethod
    def create(cls, *args: object, **kwargs: object) -> typing.Self:
        ref_args = tuple(_create_ref(arg) for arg in args)
        ref_kwargs = frozendict((name, _create_ref(value)) for name, value in kwargs.items())
        return cls(args=ref_args, kwargs=ref_kwargs, hash_value=hash((ref_args, ref_kwargs)))

    def __hash__(self) -> int:
        return self.hash_value

    @property
    def refs(self) -> typing.Iterator[_SCacheMemoryLruRef]:
        return (
            value
            for value in itertools.chain(self.args, self.kwargs.values())
            if isinstance(value, _SCacheMemoryLruRef)
        )

    def bind[V_](self, future_by_key: collections.OrderedDict[_SCacheMemoryLruKey, V_]) -> None:
        future_by_key_ref = weakref.ref(typing.cast(_FutureByKey, future_by_key))
        for ref in self.refs:
            ref.bind(future_by_key_ref, self)


@dataclasses.dataclass(frozen=True, slots=True)
class _SCacheMemoryLruCached[**P, R]:
    future: concurrent.futures.Future[R]

    def __call__(self) -> R:
        return self.future.result()


@dataclasses.dataclass(frozen=True, slots=True)
class _SCacheMemoryLruExcepterCreated[**P, R]:
    future: concurrent.futures.Future[R]
    future_by_key: collections.OrderedDict[_SCacheMemoryLruKey, concurrent.futures.Future[R]]
    key: _SCacheMemoryLruKey
    lock: threading.Lock

    def __call__(self, *, base_exception: BaseException) -> bool:
        match base_exception:
            case Exception():
                self.future.set_exception(base_exception)
            case _:
                with self.lock:
                    if self.future_by_key.get(self.key) is self.future:
                        del self.future_by_key[self.key]
                self.future.cancel()
        return False


@dataclasses.dataclass(frozen=True, slots=True)
class _SCacheMemoryLruReturnerCreated[**P, R]:
    future: concurrent.futures.Future[R]

    def __call__(self, *, r: R) -> None:
        self.future.set_result(r)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SCacheMemoryLruWrapperCreated[**P, R]:
    f: F[P, R]
    size: int
    future_by_key: collections.OrderedDict[_SCacheMemoryLruKey, concurrent.futures.Future[R]] = dataclasses.field(
        default_factory=collections.OrderedDict,
    )
    lock: threading.Lock = dataclasses.field(default_factory=threading.Lock)
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _SCacheMemoryLruWrapperCreated[P, R]] = dataclasses.field(
        default_factory=weakref.WeakKeyDictionary,
    )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _SCacheMemoryLruWrapperCreated[P, R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(
                instance, _SCacheMemoryLruWrapperCreated(f=self.f, size=self.size),
            )
        return wrapper_created

    def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_SCacheMemoryLruExcepterCreated[P, R], _SCacheMemoryLruReturnerCreated[P, R]] | _SCacheMemoryLruCached[P, R]:
        key = _SCacheMemoryLruKey.create(*p_args, **p_kwargs)
        with self.lock:
            if (future := self.future_by_key.get(key)) is not None:
                with contextlib.suppress(KeyError):
                    self.future_by_key.move_to_end(key)
                return _SCacheMemoryLruCached(future)
            while self.future_by_key and self.size <= len(self.future_by_key):
                self.future_by_key.popitem(last=False)
            future = concurrent.futures.Future()
            self.future_by_key[key] = future
            key.bind(self.future_by_key)
        return _SCacheMemoryLruExcepterCreated(future, self.future_by_key, key, self.lock), _SCacheMemoryLruReturnerCreated(future)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SCacheMemoryLruWrapperCreating:
    size: int

    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _SCacheMemoryLruWrapperCreated[P_, R_]:
        return _SCacheMemoryLruWrapperCreated(f=f, size=self.size)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    size: int = sys.maxsize

    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(
            wrapper_creating_t=_SCacheMemoryLruWrapperCreating(size=self.size),
        ).to_created_t(f=f)
