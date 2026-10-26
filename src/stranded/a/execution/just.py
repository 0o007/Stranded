__all__ = ['T']

import dataclasses
import inspect


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, slots=True)
class T[A]:
    a: A

    async def __call__(self) -> A:
        return self.a
