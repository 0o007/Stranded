__all__ = ['T']

from . import valuer, errorer, stopper

type T = valuer.T[object, object] | errorer.T[Exception, object] | stopper.T[object]
