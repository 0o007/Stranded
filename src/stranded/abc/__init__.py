__all__ = ['composer']

import importlib
import typing


if typing.TYPE_CHECKING:
    pass


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'decorator': return importlib.import_module('.decorator', __name__)
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
