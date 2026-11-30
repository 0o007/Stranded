__all__ = ['empty', 'non_empty', 'T']

lazy from . import empty, non_empty


type T = empty.T | non_empty.T
