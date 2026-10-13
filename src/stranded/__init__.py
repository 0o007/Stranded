import importlib
import typing as _typing

if _typing.TYPE_CHECKING:
    from . import abc
    from . import argparse
    from . import asyncio
    from . import base
    from . import builtins
    from . import composer_
    from .composer_ import Composer
    from . import execution
    from . import functools
    from . import logging
    from . import sqlite3
    from . import threading
    from . import types
    from . import typing


def __getattr__(name: str) -> _typing.Any:
    match name:
        case 'abc': return importlib.import_module('.abc', __name__)
        case 'argparse': return importlib.import_module('.argparse', __name__)
        case 'asyncio': return importlib.import_module('.asyncio', __name__)
        case 'base': return importlib.import_module('.base', __name__)
        case 'builtins': return importlib.import_module('.builtins', __name__)
        case 'composer_': return importlib.import_module('.composer_', __name__)
        case 'Composer': return importlib.import_module('.composer_', __name__).Composer
        case 'execution': return importlib.import_module('.execution', __name__)
        case 'functools': return importlib.import_module('.functools', __name__)
        case 'logging': return importlib.import_module('.logging', __name__)
        case 'sqlite3': return importlib.import_module('.sqlite3', __name__)
        case 'threading': return importlib.import_module('.threading', __name__)
        case 'types': return importlib.import_module('.types', __name__)
        case 'typing': return importlib.import_module('.typing', __name__)
        case _: raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = (
    'abc',
    'argparse',
    'asyncio',
    'base',
    'builtins',
    'composer_',
    'Composer',
    'execution',
    'functools',
    'logging',
    'sqlite3',
    'threading',
    'types',
    'typing',
)
