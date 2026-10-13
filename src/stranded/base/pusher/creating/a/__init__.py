__all__ = ['T', 'a_pop', 's_pop']

from . import a_pop, s_pop


type T = (
    a_pop.a_except.T
    | a_pop.s_except.T
    | s_pop.a_except.T
    | s_pop.s_except.T
)
