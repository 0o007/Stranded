from __future__ import annotations

import asyncio
import dataclasses
import inspect
import typing

from ...threading import composer_
from ..abc import argument_parser_

@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], argument_parser_.Composee[PT, RT], typing.Protocol): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], argument_parser_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], argument_parser_.Exit[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], argument_parser_.Enter[PT, RT]): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], argument_parser_.Composed[PT, RT]):
    def __call__(self, *argv: str) -> RT:  # type: ignore[override]
        r = None
        for call in super(composer_.Composed, self).__call__(*argv):
            r = call()
            if inspect.iscoroutine(r):
                r = asyncio.run(r)
        return r  # type: ignore[return-value]


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class ArgumentParser[**PT = ..., RT = typing.Any](composer_.Composer[PT, RT], argument_parser_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


Composer = ArgumentParser
argument_parser = ArgumentParser()
