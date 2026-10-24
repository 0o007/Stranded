from __future__ import annotations

import abc
import dataclasses
import typing

from ...builtins import exception_


class Exception(exception_.Exception): ...  # noqa


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Scheduler[**PT, RT](composer_.Composing[PT, RT], abc.ABC):
    # A Scheduler is its own ergonomic decorator: the wrapper Composee keeps the
    # callee's call signature. The composition machinery still receives the real
    # Composed produced by Composer.__call__.
    def __call__[ComposeeT](self, composee: ComposeeT, /) -> ComposeeT:  # type: ignore[override]
        return typing.cast(
            'ComposeeT',
            super().__call__(typing.cast('composer_.Composee[typing.Any, typing.Any]', composee)),
        )

    @abc.abstractmethod
    def submit_sync(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any: ...

    @abc.abstractmethod
    async def submit_async(
        self,
        f: typing.Callable[..., typing.Any],
        args: tuple[typing.Any, ...],
        kwargs: dict[str, typing.Any],
    ) -> typing.Any: ...
