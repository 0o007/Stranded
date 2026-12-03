__all__ = ['T']

import asyncio
import dataclasses
import typing


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    abstract_event_loop: asyncio.AbstractEventLoop
