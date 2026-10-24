import concurrent.futures
import dataclasses
import typing

from ..abc import herd_
from ...threading import composer_


Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], herd_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Future[RT](herd_.Future[RT]):
    future: concurrent.futures.Future[RT] = dataclasses.field(default_factory=concurrent.futures.Future)

    @typing.override
    def set_value(self, value: Return[RT] | Raise | Stop) -> None:
        match value:
            case Return(r=r): self.future.set_result(r)
            case Raise() as raise_: self.future.set_exception(raise_.exc_val)
            case Stop() as stop_: self.future.set_exception(stop_)

    @typing.override
    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> RT:
        return self.future.result()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], herd_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], herd_.Exit[PT, RT, Future[RT]]):
    future: Future[RT] = dataclasses.field(default_factory=Future)

    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        self.enter.future_by_key.pop(self.key, None)  # type: ignore[attr-defined]
        match value:
            case P(): pass
            case Return() | Raise() | Stop(): self.future.set_value(value)

        return ()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], herd_.Enter[PT, RT, Future[RT]]):
    @typing.override
    def __call__(
        self, value: composer_.ValueT[PT, RT], /,
    ) -> composer_.StackT:
        match value:
            case P(): return self._dispatch(*value.args, **value.kwargs)  # type: ignore[return-value]
            case _: return ()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], herd_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Herd[**PT = ..., RT = typing.Any](composer_.Composer[PT, RT], herd_.Herd[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit  # type: ignore[assignment]
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed

    @property
    @typing.override
    def future_t(self) -> type[Future[RT]]:
        return Future


Composer = Herd
herd = Herd()
