import asyncio
import dataclasses
import typing

from ..abc import throttle_
from ...asyncio import composing

type _Condition = asyncio.Condition


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], throttle_.Composee[PT, RT], typing.Protocol): ...


P = composer_.P
Raise = composer_.Raise
Return = composer_.Return
Stop = composer_.Stop


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], throttle_.Connect[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], throttle_.Exit[PT, RT]):
    async def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:  # type: ignore[override]
        async with self.enter.condition:  # type: ignore[attr-defined]
            return await super().__call__(value)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], throttle_.Enter[PT, RT]):
    condition: _Condition = dataclasses.field(default_factory=asyncio.Condition)

    async def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:  # type: ignore[override]
        # TODO: this is mostly duplicate with the threading version. Try to consolidate.
        match value:
            case P():
                state = self.state
                async with self.condition:
                    if state.num_waiting >= self.composer.max_waiting:  # type: ignore[attr-defined]
                        raise Exception(f'Exceeded {self.composer.max_waiting=}.')  # type: ignore[attr-defined]
                    elif 0 < state.num_waiting or state.cap_running <= state.num_running:
                        state.num_waiting += 1
                        await self.condition.wait_for(lambda: state.num_running < state.cap_running)
                        state.num_waiting -= 1
                    state.num_running += 1

                return self.composer.Exit(enter=self), self.composee,  # type: ignore[return-value]
            case _:
                return ()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], throttle_.Composed[PT, RT]): ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True)
class Throttle[**PT = ..., RT = typing.Any](composer_.Composing[PT, RT], throttle_.Composer[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


Composer = Throttle
throttle = Throttle()
