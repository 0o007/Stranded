from __future__ import annotations

import importlib
import typing

if typing.TYPE_CHECKING:
    from . import db_
    from .db_ import Db
    from .db_ import db


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'db_': return importlib.import_module('.db_', __name__)
        case 'Db': return importlib.import_module('.db_', __name__).Db
        case 'db': return importlib.import_module('.db_', __name__).db
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'db_',
    'Db',
    'db',
)