__all__ = ['T']

import asyncio
import collections
import contextlib
import dataclasses
import itertools
import sys
import typing
import weakref

from .... import F
from ... import subordinator


type _FutureByKey = collections.OrderedDict[_ACacheMemoryLruKey, typing.Any]


@typing.final
class _ACacheMemoryLruRef[Referent](weakref.ref[Referent]):
    __slots__ = ('future_by_key_ref', 'key')

    future_by_key_ref: weakref.ref[_FutureByKey] | None
    key: _ACacheMemoryLruKey | None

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

    def bind(self, future_by_key_ref: weakref.ref[_FutureByKey], key: _ACacheMemoryLruKey) -> None:
        self.future_by_key_ref = future_by_key_ref
        self.key = key


def _create_ref(value: typing.Any) -> typing.Hashable:
    if not type(value).__weakrefoffset__:
        return typing.cast(typing.Hashable, value)
    try:
        return _ACacheMemoryLruRef(value)
    except TypeError:
        return typing.cast(typing.Hashable, value)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ACacheMemoryLruKey:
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
    def refs(self) -> typing.Iterator[_ACacheMemoryLruRef[typing.Any]]:
        return (
            value
            for value in itertools.chain(self.args, self.kwargs.values())
            if isinstance(value, _ACacheMemoryLruRef)
        )

    def bind(self, future_by_key: _FutureByKey) -> None:
        future_by_key_ref = weakref.ref(future_by_key)
        for ref in self.refs:
            ref.bind(future_by_key_ref, self)


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheMemoryLruCached[**P, R]:
    future: asyncio.Future[R]

    async def __call__(self) -> R:
        if self.future.done():
            return self.future.result()
        return await asyncio.shield(self.future)


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheMemoryLruExcepterCreated[**P, R]:
    future: asyncio.Future[R]
    future_by_key: collections.OrderedDict[_ACacheMemoryLruKey, asyncio.Future[R]]
    key: _ACacheMemoryLruKey

    async def __call__(self, *, base_exception: BaseException) -> bool:
        match base_exception:
            case Exception():
                self.future.set_exception(base_exception)
            case _:
                if self.future_by_key.get(self.key) is self.future:
                    del self.future_by_key[self.key]
                self.future.cancel()
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheMemoryLruReturnerCreated[**P, R]:
    future: asyncio.Future[R]

    async def __call__(self, *, r: R) -> None:
        self.future.set_result(r)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ACacheMemoryLruWrapperCreated[**P, R]:
    f: F[P, R]
    size: int
    future_by_key: collections.OrderedDict[_ACacheMemoryLruKey, asyncio.Future[R]] = dataclasses.field(
        default_factory=collections.OrderedDict,
    )
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _ACacheMemoryLruWrapperCreated[..., R]] = dataclasses.field(
        default_factory=weakref.WeakKeyDictionary,
    )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _ACacheMemoryLruWrapperCreated[..., R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(
                instance, _ACacheMemoryLruWrapperCreated(f=self.f, size=self.size),
            )
        return wrapper_created

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_ACacheMemoryLruExcepterCreated[P, R], _ACacheMemoryLruReturnerCreated[P, R]] | _ACacheMemoryLruCached[P, R]:
        key = _ACacheMemoryLruKey.create(*p_args, **p_kwargs)
        if (future := self.future_by_key.get(key)) is not None:
            with contextlib.suppress(KeyError):
                self.future_by_key.move_to_end(key)
            return _ACacheMemoryLruCached(future)
        while self.future_by_key and self.size <= len(self.future_by_key):
            self.future_by_key.popitem(last=False)
        future = asyncio.get_running_loop().create_future()
        self.future_by_key[key] = future
        key.bind(self.future_by_key)
        return _ACacheMemoryLruExcepterCreated(future, self.future_by_key, key), _ACacheMemoryLruReturnerCreated(future)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ACacheMemoryLruWrapperCreating:
    size: int

    def to_created_t[**P, R](self, *, f: F[P, R]) -> _ACacheMemoryLruWrapperCreated[P, R]:
        return _ACacheMemoryLruWrapperCreated(f=f, size=self.size)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    size: int = sys.maxsize

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(
            wrapper_creating_t=_ACacheMemoryLruWrapperCreating(size=self.size),
        ).to_created_t(f=f)
