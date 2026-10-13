__all__ = ['T']

import abc as abc_
import dataclasses
import inspect
import typing

from .. import abc


Raise = abc.composer.Raise
Stop = abc.composer.Stop
Param = abc.composer.Param
Return = abc.composer.Return
type ValueT[**ParamT_, RetT_] = abc.composer.ValueT[ParamT_, RetT_]
type StackT = tuple[
    ValueT[typing.Any, typing.Any]
    | Composee[typing.Any, typing.Any]
    | Connect[typing.Any, typing.Any]
    | Exit[typing.Any, typing.Any]
    | Enter[typing.Any, typing.Any]
    | Composed[typing.Any, typing.Any],
    ...,
]


class Composee[**ParamT, RetT](abc.composer.Composee[ParamT, RetT], typing.Protocol):
    async def __call__(*args: ParamT.args, **kwargs: ParamT.kwargs) -> RetT: ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**ParamT, RetT](abc.composer.Connect[ParamT, RetT], abc_.ABC):
    async def __call__(self, value: ValueT[ParamT, RetT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**ParamT, RetT](abc.composer.Exit[ParamT, RetT], abc_.ABC):
    async def __call__(self, value: ValueT[ParamT, RetT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**ParamT, RetT](abc.composer.Enter[ParamT, RetT], abc_.ABC):
    async def __call__(self, value: ValueT[ParamT, RetT], /) -> StackT: return super().__call__(value)


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**ParamT, RetT](abc.composer.Composed[ParamT, RetT], abc_.ABC):
    async def __call__(self, *args: ParamT.args, **kwargs: ParamT.kwargs) -> RetT:
        value: Param[ParamT] | Raise | Return[RetT] | Stop = Param(args=args, kwargs=kwargs)
        stack = list(self.stack)
        while stack:
            match stack.pop():
                case Param() | Raise() | Return() | Stop() as value_: value = value_
                case Enter() | Exit() | Connect() as get_stack_: stack += await get_stack_(value)
                case Composed() as composed_ if isinstance(value, Param): stack += composed_.stack
                case composee_ if isinstance(value, Param):
                    try:
                        value = Return(ret=await composee_(*value.args, **value.kwargs))
                    except Stop as stopped_:
                        value = stopped_
                    except Exception as exception_:
                        value = Raise(exc_type=type(exception_), exc_val=exception_, exc_tb=exception_.__traceback__)

        match value:
            case Stop() as stop_: raise stop_
            case Raise() as raise_: raise raise_.exc_val
            case Return() as return_: return return_.ret  # type: ignore[no-any-return]
            case _: raise Exception(f'{type(self).__name__} call completed with invalid {value=!r}')


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composing[**ParamT, RetT](abc.composer.T[ParamT, RetT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed


T = Composing
