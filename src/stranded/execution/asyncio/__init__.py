from __future__ import annotations

import importlib
import typing

if typing.TYPE_CHECKING:
    from . import scheduler_
    from .scheduler_ import Scheduler


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'scheduler_': return importlib.import_module('.scheduler_', __name__)
        case 'Scheduler': return importlib.import_module('.scheduler_', __name__).Scheduler
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'scheduler_',
    'Scheduler',
)
