from __future__ import annotations

import importlib
import typing

if typing.TYPE_CHECKING:
    from . import logger_
    from .logger_ import Logger


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'logger_': return importlib.import_module('.logger_', __name__)
        case 'Logger': return importlib.import_module('.logger_', __name__).Logger
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'logger_',
    'Logger',
)