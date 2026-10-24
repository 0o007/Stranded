import dataclasses
import typing

from ..abc import retry_
from ...asyncio import composing


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], retry_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], retry_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], retry_.Exit[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], retry_.Enter[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], retry_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Retry[**PT = ..., RT = typing.Any](composer_.Composing[PT, RT], retry_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


Composer = Retry
retry = Retry()
