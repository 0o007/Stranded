__all__ = ['T']

from . import asynchronous, synchronous


type T = asynchronous.T | synchronous.T
