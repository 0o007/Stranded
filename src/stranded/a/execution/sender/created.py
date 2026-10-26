__all__ = ['T']

import dataclasses
import inspect

from ... import F


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[R]: ...
