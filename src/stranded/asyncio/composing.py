__all__ = ['T']

import abc as abc_
import dataclasses
import inspect
import typing

from .. import abc


Raise = abc.composer.Raise
Stop = abc.composer.Stop
P = abc.composer.P
Return = abc.composer.Return
type ValueT[**PT_, RT_] = abc.composer.ValueT[PT_, RT_]
type StackT = tuple[
    ValueT[typing.Any, typing.Any]
    | Composee[typing.Any, typing.Any]
    | Connect[typing.Any, typing.Any]
    | Exit[typing.Any, typing.Any]
    | Enter[typing.Any, typing.Any]
    | Composed[typing.Any, typing.Any],
    ...,
]


class Composee[**PT, RT](abc.composer.Composee[PT, RT], typing.Protocol):
    async def __call__(*args: PT.args, **kwargs: PT.kwargs) -> RT: ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](abc.composer.Connect[PT, RT], abc_.ABC):
    async def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](abc.composer.Exit[PT, RT], abc_.ABC):
    async def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](abc.composer.Enter[PT, RT], abc_.ABC):
    async def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](abc.composer.Composed[PT, RT], abc_.ABC):
    async def __call__(self, *args: PT.args, **kwargs: PT.kwargs) -> RT:
        value: P[PT] | Raise | Return[RT] | Stop = P(args=args, kwargs=kwargs)
        stack = list(self.stack)
        while stack:
            match stack.pop():
                case P() | Raise() | Return() | Stop() as value_: value = value_
                case Enter() | Exit() | Connect() as get_stack_: stack += await get_stack_(value)
                case Composed() as composed_ if isinstance(value, P): stack += composed_.stack
                case composee_ if isinstance(value, P):
                    try:
                        value = Return(r=await composee_(*value.args, **value.kwargs))
                    except Stop as stopped_:
                        value = stopped_
                    except Exception as exception_:
                        value = Raise(exc_type=type(exception_), exc_val=exception_, exc_tb=exception_.__traceback__)

        match value:
            case Stop() as stop_: raise stop_
            case Raise() as raise_: raise raise_.exc_val
            case Return() as return_: return return_.r  # type: ignore[no-any-return]
            case _: raise Exception(f'{type(self).__name__} call completed with invalid {value=!r}')


@dataclasses.dataclass(frozen=True, kw_only=True)
class T[**PT, RT](abc.composer.T[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed
