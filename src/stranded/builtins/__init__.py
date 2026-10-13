from __future__ import annotations

import importlib
import typing

if typing.TYPE_CHECKING:
    from . import exception_
    from .exception_ import Exception


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'exception_': return importlib.import_module('.exception_', __name__)
        case 'Exception': return importlib.import_module('.exception_', __name__).Exception
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'exception_',
    'Exception',
)
