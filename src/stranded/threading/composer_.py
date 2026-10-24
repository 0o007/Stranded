import abc
import dataclasses
import typing

Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return
type ValueT[**PT_, RT_] = composer_.ValueT[PT_, RT_]
type StackT = tuple[
    ValueT[typing.Any, typing.Any]
    | Composee[typing.Any, typing.Any]
    | Connect[typing.Any, typing.Any]
    | Exit[typing.Any, typing.Any]
    | Enter[typing.Any, typing.Any]
    | Composed[typing.Any, typing.Any],
    ...,
]


class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol):
    def __call__(*args: PT.args, **kwargs: PT.kwargs) -> RT: ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC):
    def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], abc.ABC):
    def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], abc.ABC):
    def __call__(self, value: ValueT[PT, RT], /) -> StackT: return super().__call__(value)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC):
    def __call__(self, *args: PT.args, **kwargs: PT.kwargs) -> RT:
        value: P[PT] | Raise | Return[RT] | Stop = P(args=args, kwargs=kwargs)
        stack = list(self.stack)
        while stack:
            match stack.pop():
                case P() | Raise() | Return() | Stop() as value_: value = value_
                case Enter() | Exit() | Connect() as get_stack_: stack += get_stack_(value)
                case Composed() as composed_ if isinstance(value, P): stack += composed_.stack
                case composee_ if isinstance(value, P):
                    try:
                        value = Return(r=composee_(*value.args, **value.kwargs))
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
class Composer[**PT, RT](composer_.Composing[PT, RT]):
    Composee: typing.ClassVar = Composee
    Connect: typing.ClassVar = Connect
    Exit: typing.ClassVar = Exit
    Enter: typing.ClassVar = Enter
    Composed: typing.ClassVar = Composed
