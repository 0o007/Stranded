__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from . import sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SJustStoppedF:
    def __call__(self) -> typing.Never:
        raise concurrent.futures.CancelledError


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    def __call__(self) -> sender.T[typing.Never]:
        return sender.T.of_f(_SJustStoppedF())
