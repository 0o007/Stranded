from __future__ import annotations

import abc
import dataclasses
import typing
import weakref

type GenerateKey = typing.Callable[..., Key]
type Key = typing.Hashable


Raise = composer_.Raise
Stop = composer_.Stop
Param = composer_.Param
Return = composer_.Return


@dataclasses.dataclass(frozen=True, kw_only=True)
class Future[RetT](abc.ABC):

    @abc.abstractmethod
    def set_value(self, value: Return[RetT] | Raise | Stop) -> None: ...

    @abc.abstractmethod
    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> typing.Any: ...

    def __get__(self, instance: composer_.Instance, owner: type[object] | None) -> typing.Self:
        return self


@typing.runtime_checkable
class Composee[**ParamT, RetT](composer_.Composee[ParamT, RetT], typing.Protocol): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**ParamT, RetT](composer_.Connect[ParamT, RetT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**ParamT, RetT, FutureT](composer_.Exit[ParamT, RetT], abc.ABC):
    future: FutureT
    key: Key


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**ParamT, RetT, FutureT](composer_.Enter[ParamT, RetT], abc.ABC):
    # The in-flight-call cache lives on the Enter now that Enter/Exit no longer reach Composed.
    future_by_key: dict[Key, FutureT] = dataclasses.field(default_factory=dict)

    @staticmethod
    def create_key(*args: ParamT.args, **kwargs: ParamT.kwargs) -> Key:
        return tuple(args), tuple(sorted([*kwargs.items()]))

    def _dispatch(
        self, *args: ParamT.args, **kwargs: ParamT.kwargs,
    ) -> tuple[Exit[ParamT, RetT, Future[RetT]], Composee[ParamT, RetT]] | tuple[Future[RetT]]:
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
class Composed[**ParamT, RetT](composer_.Composed[ParamT, RetT], abc.ABC):
    # Enters rather than whole bound compositions: a bound composition holds the bound composee,
    # which refers back to the instance that keys it here, and so would outlive it forever.
    enter_by_instance: weakref.WeakKeyDictionary[
        composer_.Instance, composer_.EnterT[ParamT, RetT],
    ] = dataclasses.field(default_factory=weakref.WeakKeyDictionary)

    @typing.override
    def create_enter(self, instance: composer_.Instance) -> composer_.EnterT[ParamT, RetT]:
        if (enter := self.enter_by_instance.get(instance)) is not None:
            return enter
        match self.enter:
            case Enter() as enter_:
                return self.enter_by_instance.setdefault(instance, dataclasses.replace(enter_, future_by_key={}))
        assert False, "unreachable"


@dataclasses.dataclass(frozen=True, kw_only=True)
class Herd[**ParamT, RetT](composer_.Composing[ParamT, RetT], abc.ABC):
    @property
    @abc.abstractmethod
    def future_t(self) -> type: ...


Composer = Herd
