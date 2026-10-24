from __future__ import annotations

import abc
import ast
import dataclasses
import inspect
import pathlib
import sqlite3
import threading
import typing

type GenerateKey = typing.Callable[..., Key]
type Key = typing.Hashable


Raise = composer_.Raise
Stop = composer_.Stop
P = composer_.P
Return = composer_.Return


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], abc.ABC):
    key: str

    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        match value:
            case P() | Raise() | Stop(): pass
            case Return():
                assert self.enter.composer.deserialize(  # type: ignore[attr-defined]
                    r := self.enter.composer.serialize(value.r)  # type: ignore[attr-defined]
                ) == value.r, 'Return value must be deserializable from its serialized form.'

                with self.enter.lock:  # type: ignore[attr-defined]
                    self.enter.connection.execute(  # type: ignore[attr-defined]
                        f'INSERT INTO `{self.enter.table_name}` (key, r) VALUES (?, ?)',  # type: ignore[attr-defined]
                        (self.key, r,)
                    )

        return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], abc.ABC):
    # The connection and its per-composition metadata live on the Enter now that
    # Enter/Exit no longer reach Composed.
    connection: sqlite3.Connection
    instance: composer_.Instance
    table_name: str
    lock: threading.Lock = dataclasses.field(default_factory=threading.Lock)

    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        match value:
            case Raise() | Return() | Stop(): return ()
            case P():
                (bound := inspect.signature(self.composee).bind(*value.args, **value.kwargs)).apply_defaults()
                key = repr((self.instance, bound.args, tuple(sorted(bound.kwargs))))

                with self.lock:
                    r = self.connection.execute(
                        f'SELECT r FROM `{self.table_name}` WHERE key = ?',
                        (key,),
                    ).fetchone()
                if r:
                    return Return(r=self.composer.deserialize(r[0])),  # type: ignore[attr-defined]

                return self.composer.Exit(enter=self, key=key), self.composee,  # type: ignore[call-arg]

        raise ValueError(f'Invalid {value=}')


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC):
    def __get__(self, instance: composer_.Instance, owner: type[object] | None) -> typing.Self:
        match self.stack[-1]:
            case Enter() as enter_:
                return dataclasses.replace(
                    self,
                    stack=(
                        *self.stack[:-1],
                        dataclasses.replace(
                            enter_, composee=enter_.composee.__get__(instance, owner), instance=instance,
                        ),
                    ),
                )
        assert False, "unreachable"


# Aliases for annotation use. The Db ClassVars below shadow the class names within
# Db's scope, so annotations must reference these instead.
type ComposeeT[**PT, RT] = Composee[PT, RT]
type ConnectT[**PT, RT] = Connect[PT, RT]
type ExitT[**PT, RT] = Exit[PT, RT]
type EnterT[**PT, RT] = Enter[PT, RT]
type ComposedT[**PT, RT] = Composed[PT, RT]


@dataclasses.dataclass(frozen=True, kw_only=True)
class Db[**PT, RT](composer_.Composing[PT, RT], abc.ABC):
    type Version = str

    deserialize: typing.Callable[[str], RT] = ast.literal_eval
    path: pathlib.Path = pathlib.Path.home() / '.cache' / 'stranded' / 'sqlite3' / 'db'
    serialize: typing.Callable[[RT], str] = repr
    version: Version = '0.0.0'

    Composee: typing.ClassVar[type[Composee[typing.Any, typing.Any]]]
    Connect: typing.ClassVar[type[Connect[typing.Any, typing.Any]]]
    Exit: typing.ClassVar[type[Exit[typing.Any, typing.Any]]]
    Enter: typing.ClassVar[type[Enter[typing.Any, typing.Any]]]
    Composed: typing.ClassVar[type[Composed[typing.Any, typing.Any]]]

    def __call__(self, composee: ComposeeT[PT, RT], /) -> ComposedT[PT, RT]:
        table_name = f'{composee.__module__}.{composee.__qualname__}.{self.version}'
        (connection := sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)).execute(
            f'CREATE TABLE IF NOT EXISTS `{table_name}` '  # noqa
            f'(key TEXT PRIMARY KEY NOT NULL UNIQUE, r TEXT NOT NULL)',  # noqa
        )

        return self.Composed(  # type: ignore[return-value]
            __doc__=str(composee.__doc__),
            __module__=str(composee.__module__),
            __name__=str(composee.__name__),
            __qualname__=str(composee.__qualname__),
            __signature__=inspect.signature(composee),
            composer=self,
            stack=(
                self.Enter(  # type: ignore[call-arg]
                    composer=self,
                    composee=composee,
                    connection=connection,
                    instance=None,
                    table_name=table_name,
                ),
            ),
        )


Composer = Db
