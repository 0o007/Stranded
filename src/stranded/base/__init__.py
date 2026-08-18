import importlib as _importlib
import types as _types
import typing as _typing

if _typing.TYPE_CHECKING:
    from . import asynchronous
    from . import called
    from . import calling
    from . import chained
    from . import chaining
    from . import composing
    from . import composed
    from . import decorated
    from . import decoratee
    from . import decorating
    from . import entered
    from . import entering
    from . import exited
    from . import exiting
    from . import nesting
    from . import nested
    from . import synchronous
    from . import synchrony


def __getattr__(name: str) -> _types.ModuleType:
    match name:
        case 'asynchronous': return _importlib.import_module('.asynchronous', __name__)
        case 'called': return _importlib.import_module('.called', __name__)
        case 'calling': return _importlib.import_module('.calling', __name__)
        case 'chained': return _importlib.import_module('.chained', __name__)
        case 'chaining': return _importlib.import_module('.chaining', __name__)
        case 'composed': return _importlib.import_module('.composed', __name__)
        case 'composing': return _importlib.import_module('.composing', __name__)
        case 'decorated': return _importlib.import_module('.decorated', __name__)
        case 'decoratee': return _importlib.import_module('.decoratee', __name__)
        case 'decorating': return _importlib.import_module('.decorating', __name__)
        case 'entered': return _importlib.import_module('.entered', __name__)
        case 'entering': return _importlib.import_module('.entering', __name__)
        case 'exited': return _importlib.import_module('.exited', __name__)
        case 'exiting': return _importlib.import_module('.exiting', __name__)
        case 'nested': return _importlib.import_module('.nested', __name__)
        case 'nesting': return _importlib.import_module('.nesting', __name__)
        case 'synchronous': return _importlib.import_module('.synchronous', __name__)
        case 'synchrony': return _importlib.import_module('.synchrony', __name__)
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'asynchronous',
    'called',
    'calling',
    'chained',
    'chaining',
    'composed',
    'composing',
    'decorated',
    'decoratee',
    'decorating',
    'entered',
    'entering',
    'exited',
    'exiting',
    'nesting',
    'nested',
    'synchronous',
    'synchrony',
)
