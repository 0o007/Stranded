__all__ = ['T']

import dataclasses
import functools
import typing


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Calling[RetT]:
    func: functools.partial[RetT]

    def __call__(self) -> typing.Generator[functools.partial[RetT], None, None]:
        yield self.func


T = Calling
