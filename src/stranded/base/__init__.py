import importlib as _importlib
import typing as _typing

if _typing.TYPE_CHECKING:
    from . import called
    from . import calling
    from . import composed
    from . import composing
    from . import decorated
    from . import decorating
    from . import entered
    from . import entering
    from . import exited
    from . import exiting


def __getattr__(name: str) -> _typing.Any:
    match name:
        case 'called': return _importlib.import_module('.called', __name__)
        case 'calling': return _importlib.import_module('.calling', __name__)
        case 'composed': return _importlib.import_module('.composed', __name__)
        case 'composing': return _importlib.import_module('.composing', __name__)
        case 'decorated': return _importlib.import_module('.decorated', __name__)
        case 'decorating': return _importlib.import_module('.decorating', __name__)
        case 'entered': return _importlib.import_module('.entered', __name__)
        case 'entering': return _importlib.import_module('.entering', __name__)
        case 'exited': return _importlib.import_module('.exited', __name__)
        case 'exiting': return _importlib.import_module('.exiting', __name__)
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'called',
    'calling',
    'composed',
    'composing',
    'decorated',
    'decorating',
    'entered',
    'entering',
    'exited',
    'exiting',
)
