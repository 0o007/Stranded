__all__ = [
    'composed',
    'composing',
    'pushed',
    'pushing',
    'popped',
    'popping',
]

import importlib
import typing


if typing.TYPE_CHECKING:
    from . import composing


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'composed': return importlib.import_module('.composed', __name__)
        case 'composing': return importlib.import_module('.composing', __name__)
        case 'pushed': return importlib.import_module('.pushed', __name__)
        case 'pushing': return importlib.import_module('.pushing', __name__)
        case 'popped': return importlib.import_module('.popped', __name__)
        case 'popping': return importlib.import_module('.popping', __name__)
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
