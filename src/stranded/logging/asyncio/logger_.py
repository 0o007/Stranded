import dataclasses
import typing

from ...asyncio import composing
from ..abc import logger_

@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], logger_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], logger_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], logger_.Exit[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], logger_.Enter[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], logger_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Logger[**PT, RT](composer_.Composing[PT, RT], logger_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit  # type: ignore[assignment]
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


Composer = Logger
