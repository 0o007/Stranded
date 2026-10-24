import dataclasses
import typing

from ...asyncio import composing
from ..abc import db_


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], db_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], db_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], db_.Exit[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], db_.Enter[PT, RT]): ...  # type: ignore[misc]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], db_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Db[**PT = ..., RT = typing.Any](composer_.Composing[PT, RT], db_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


Composer = Db
db = Db()
