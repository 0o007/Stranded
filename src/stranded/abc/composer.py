__all__ = ['T']

import abc
import annotationlib
import dataclasses
import inspect
import types
import typing

type Instance = object

type ValueT[**PT_, RT_] = P[PT_] | Raise | Return[RT_] | Stop
type StackT = tuple[
    ValueT[typing.Any, typing.Any]
    | Composee[typing.Any, typing.Any]
    | Connect[typing.Any, typing.Any]
    | Exit[typing.Any, typing.Any]
    | Enter[typing.Any, typing.Any]
    | Composed[typing.Any, typing.Any],
    ...,
]


def replace[T](obj: T, /, **changes: typing.Any) -> T:
    """Copy `obj` - a frozen dataclass - with `changes` applied.

    `dataclasses.replace` re-runs `__init__`, which costs several times as much as copying the
    instance dict does. Binding a composition to an instance happens on every attribute access, so
    it is worth copying directly.
    """
    copy = object.__new__(type(obj))
    copy.__dict__.update(obj.__dict__, **changes)
    return copy


@dataclasses.dataclass(frozen=True)
class Raise:
    exc_type: type[BaseException]
    exc_val: BaseException
    exc_tb: types.TracebackType | None


@dataclasses.dataclass(frozen=True)
class Stop(BaseException): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class P[**PT]:
    args: PT.args
    kwargs: PT.kwargs


@dataclasses.dataclass(frozen=True)
class Return[RT]:
    r: RT


class Composee[**PT, RT](typing.Protocol):
    __doc__: str
    __module__: str
    __name__: str
    __qualname__: str
    def __call__(self, *args: PT.args, **kwargs: PT.kwargs) -> RT: ...
    def __get__(self, instance: Instance, owner: type[object] | None) -> typing.Self: ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](abc.ABC):
    sender: Composed[PT, RT]
    receiver: Composed[typing.Any, typing.Any]
    composer: T[PT, RT]
    
    def __call__(self, value: ValueT[PT, RT], /) -> StackT:
        match value:
            case P() as p_: return *self.receiver.stack, p_
            case Raise() as raise_: return raise_,
            case Return() as return_: return *self.receiver.stack, P(args=(return_.r,), kwargs={}),
            case Stop() as stop_: return stop_,


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](abc.ABC):
    enter: Enter[PT, RT]

    @property
    def composer(self) -> T[typing.Any, typing.Any]: return self.enter.composer

    def __call__(self, value: ValueT[PT, RT], /) -> StackT:
        return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](abc.ABC):
    composer: T[PT, RT]
    composee: Composee[PT, RT]

    def __call__(self, value: ValueT[PT, RT], /) -> StackT:
        match value, self.composee:
            case P(), Composed() as composed_: return self.composer.Exit(enter=self), *composed_.stack
            case P(), composee_: return self.composer.Exit(enter=self), composee_,
            case _: return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](abc.ABC):
    __doc__: str
    __module__: str
    __name__: str
    __qualname__: str
    __signature__: inspect.Signature
    composer: T[PT, RT]
    stack: StackT
    owner: type[object] | None = None
    name: str | None = None

    @abc.abstractmethod
    def __call__(self, *args: PT.args, **kwargs: PT.kwargs) -> RT: ...

    @property
    def enter(self) -> Enter[PT, RT]:
        """The Enter t the bottom of the stack, which holds whatever state the composition has."""
        match self.stack[-1]:
            case Enter() as enter_: return enter_
        assert False, "unreachable"

    def create_enter(self, instance: Instance) -> Enter[PT, RT]:
        """Return the Enter that `instance`'s copy of this composition composes with.

        Composers that keep per-instance state override this to hand each instance its own. Note
        that whatever they hold it in must not refer back to `instance`, or the instance can never
        be collected - which is why they hold Enters rather than whole bound compositions.
        """
        return self.enter

    def __set_name__(self, owner: type[object], name: str) -> None:
        object.__setattr__(self, 'owner', owner)
        object.__setattr__(self, 'name', name)

    def __get__(self, instance: Instance, owner: type[object] | None) -> typing.Self:
        if instance is None:
            return self
        enter = self.create_enter(instance)
        return replace(
            self, stack=(*self.stack[:-1], replace(enter, composee=enter.composee.__get__(instance, owner))),
        )

    def __or__[**ReceiverPT, ReceiverRT](
        self,
        receiver: Composed[ReceiverPT, ReceiverRT],
        /,
    ) -> Composed[PT, ReceiverRT]:
        return dataclasses.replace(
            self,
            __doc__=f"{self.__doc__}\n\n{receiver.__doc__}",
            __signature__=inspect.Signature().replace(
                parameters=tuple(self.__signature__.parameters.values()),
                return_annotation=receiver.__signature__.return_annotation,
            ),
            stack=(self.composer.Connect(composer=self.composer, receiver=receiver, sender=self), *self.stack),
        )


# Aliases for annotation use. The T ClassVars below shadow the class names
# within T's scope, so annotations must reference these instead.
type ComposeeT[**PT, RT] = Composee[PT, RT]
type ConnectT[**PT, RT] = Connect[PT, RT]
type ExitT[**PT, RT] = Exit[PT, RT]
type EnterT[**PT, RT] = Enter[PT, RT]
type ComposedT[**PT, RT] = Composed[PT, RT]


@dataclasses.dataclass(frozen=True, kw_only=True)
class T[**PT, RT](abc.ABC):
    Composee: typing.ClassVar[type[Composee[typing.Any, typing.Any]]]
    Connect: typing.ClassVar[type[Connect[typing.Any, typing.Any]]]
    Exit: typing.ClassVar[type[Exit[typing.Any, typing.Any]]]
    Enter: typing.ClassVar[type[Enter[typing.Any, typing.Any]]]
    Composed: typing.ClassVar[type[Composed[typing.Any, typing.Any]]]

    def __call__[**CallPT, CallRT](
        self, composee: ComposeeT[CallPT, CallRT], /,
    ) -> ComposedT[CallPT, CallRT]:
        return self.Composed(
            __doc__=str(composee.__doc__),
            __module__=str(composee.__module__),
            __name__=str(composee.__name__),
            __qualname__=str(composee.__qualname__),
            __signature__=inspect.signature(composee, annotation_format=annotationlib.Format.FORWARDREF),
            composer=self,
            stack=(self.Enter(composer=self, composee=composee),)
        )
