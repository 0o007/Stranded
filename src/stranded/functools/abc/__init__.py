from __future__ import annotations

import importlib
import typing

if typing.TYPE_CHECKING:
    from . import herd_
    from .herd_ import Herd
    from . import lru_cache_
    from .lru_cache_ import LruCache
    from . import retry_
    from .retry_ import Retry
    from . import throttle_
    from .throttle_ import Throttle


def __getattr__(name: str) -> typing.Any:
    match name:
        case 'herd_': return importlib.import_module('.herd_', __name__)
        case 'Herd': return importlib.import_module('.herd_', __name__).Herd
        case 'lru_cache_': return importlib.import_module('.lru_cache_', __name__)
        case 'LruCache': return importlib.import_module('.lru_cache_', __name__).LruCache
        case 'retry_': return importlib.import_module('.retry_', __name__)
        case 'Retry': return importlib.import_module('.retry_', __name__).Retry
        case 'throttle_': return importlib.import_module('.throttle_', __name__)
        case 'Throttle': return importlib.import_module('.throttle_', __name__).Throttle
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'herd_',
    'Herd',
    'lru_cache_',
    'LruCache',
    'retry_',
    'Retry',
    'throttle_',
    'Throttle',
)
