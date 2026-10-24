from __future__ import annotations

import abc
import dataclasses
import typing
import weakref

type GenerateKey = typing.Callable[..., Key]
type Key = typing.Hashable


Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return


@dataclasses.dataclass(frozen=True, kw_only=True)
class Future[RT](abc.ABC):

    @abc.abstractmethod
    def set_value(self, value: Return[RT] | Raise | Stop) -> None: ...

    @abc.abstractmethod
    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> typing.Any: ...

    def __get__(self, instance: composer_.Instance, owner: type[object] | None) -> typing.Self:
        return self


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT, FutureT](composer_.Exit[PT, RT], abc.ABC):
    future: FutureT
    key: Key


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT, FutureT](composer_.Enter[PT, RT], abc.ABC):
    # The in-flight-call cache lives on the Enter now that Enter/Exit no longer reach Composed.
    future_by_key: dict[Key, FutureT] = dataclasses.field(default_factory=dict)

    @staticmethod
    def create_key(*args: PT.args, **kwargs: PT.kwargs) -> Key:
        return tuple(args), tuple(sorted([*kwargs.items()]))

    def _dispatch(
        self, *args: PT.args, **kwargs: PT.kwargs,
    ) -> tuple[Exit[PT, RT, Future[RT]], Composee[PT, RT]] | tuple[Future[RT]]:
        key = self.create_key(*args, **kwargs)
        future = self.future_by_key.get(key)
        match future is None:
            case True:
                future = self.future_by_key[key] = self.composer.future_t()  # type: ignore[attr-defined]
                return self.composer.Exit(enter=self, future=future, key=key), self.composee  # type: ignore[call-arg, return-value]
            case False:
                return future,
        assert False, "Unreachable"


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC):
    # Enters rather than whole bound compositions: a bound composition holds the bound composee,
    # which refers back to the instance that keys it here, and so would outlive it forever.
    enter_by_instance: weakref.WeakKeyDictionary[
        composer_.Instance, composer_.EnterT[PT, RT],
    ] = dataclasses.field(default_factory=weakref.WeakKeyDictionary)

    @typing.override
    def create_enter(self, instance: composer_.Instance) -> composer_.EnterT[PT, RT]:
        if (enter := self.enter_by_instance.get(instance)) is not None:
            return enter
        match self.enter:
            case Enter() as enter_:
                return self.enter_by_instance.setdefault(instance, dataclasses.replace(enter_, future_by_key={}))
        assert False, "unreachable"


@dataclasses.dataclass(frozen=True, kw_only=True)
class Herd[**PT, RT](composer_.Composing[PT, RT], abc.ABC):
    @property
    @abc.abstractmethod
    def future_t(self) -> type: ...


Composer = Herd
