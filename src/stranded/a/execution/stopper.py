__all__ = ['T']

import asyncio
import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    f: F[[asyncio.CancelledError], A]
