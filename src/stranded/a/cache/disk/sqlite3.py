__all__ = ['T']

import annotationlib
import ast
import dataclasses
import inspect
import pathlib
import sqlite3
import threading
import typing
import weakref

from ... import F, subordinator


@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3Cached[**P, R]:
    r: R

    async def __call__(self) -> R:
        return self.r


@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3ExcepterCreated[**P, R]:
    async def __call__(self, *, base_exception: BaseException) -> bool:
        return False


@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3ReturnerCreated[**P, R]:
    caller_created: _ACacheDiskSqlite3CallerCreated[P, R]
    key: str

    async def __call__(self, *, r: R) -> None:
        serialized = self.caller_created.serialize(r)
        assert self.caller_created.deserialize(serialized) == r, (
            'Return value must be deserializable from its serialized form.'
        )
        with self.caller_created.lock:
            self.caller_created.connection.execute(
                f'INSERT OR REPLACE INTO `{self.caller_created.table_name}` (key, r) VALUES (?, ?)',
                (self.key, serialized),
            )


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True, weakref_slot=True)
class _ACacheDiskSqlite3CallerCreated[**P, R]:
    bound_signature: inspect.Signature
    connection: sqlite3.Connection
    deserialize: typing.Callable[[str], typing.Any]
    instance: object = None
    lock: threading.Lock
    serialize: typing.Callable[[typing.Any], str]
    signature: inspect.Signature
    table_name: str

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_ACacheDiskSqlite3ExcepterCreated[P, R], _ACacheDiskSqlite3ReturnerCreated[P, R]] | _ACacheDiskSqlite3Cached[P, R]:
        (bound_arguments := self.signature.bind(*p_args, **p_kwargs)).apply_defaults()
        key = repr((self.instance, bound_arguments.args, tuple(sorted(bound_arguments.kwargs.items()))))
        with self.lock:
            row = self.connection.execute(f'SELECT r FROM `{self.table_name}` WHERE key = ?', (key,)).fetchone()
        if row is not None:
            return _ACacheDiskSqlite3Cached(self.deserialize(row[0]))
        return _ACacheDiskSqlite3ExcepterCreated(), _ACacheDiskSqlite3ReturnerCreated(self, key)

    def __get__(self, instance: object, owner: type[object] | None = None) -> _ACacheDiskSqlite3CallerCreated[..., R]:
        return dataclasses.replace(self, instance=instance, signature=self.bound_signature)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ACacheDiskSqlite3CallerCreating:
    deserialize: typing.Callable[[str], typing.Any]
    path: pathlib.Path
    serialize: typing.Callable[[typing.Any], str]
    version: str

    def to_created_t[**P, R](self, *, f: F[P, R]) -> _ACacheDiskSqlite3CallerCreated[P, R]:
        table_name = f'{f.__module__}.{f.__qualname__}.{self.version}'
        connection = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        connection.execute(
            f'CREATE TABLE IF NOT EXISTS `{table_name}` (key TEXT PRIMARY KEY NOT NULL UNIQUE, r TEXT NOT NULL)',
        )
        signature = inspect.signature(f, annotation_format=annotationlib.Format.FORWARDREF)
        caller_created: _ACacheDiskSqlite3CallerCreated[P, R] = _ACacheDiskSqlite3CallerCreated(
            bound_signature=signature.replace(parameters=tuple(signature.parameters.values())[1:]),
            connection=connection,
            deserialize=self.deserialize,
            lock=threading.Lock(),
            serialize=self.serialize,
            signature=signature,
            table_name=table_name,
        )
        weakref.finalize(caller_created, connection.close)
        return caller_created


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    deserialize: typing.Callable[[str], typing.Any] = ast.literal_eval
    path: pathlib.Path = pathlib.Path.home() / '.cache' / 'stranded' / 'sqlite3' / 'db'
    serialize: typing.Callable[[typing.Any], str] = repr
    version: str = '0.0.0'

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(
            caller_creating_t=_ACacheDiskSqlite3CallerCreating(
                deserialize=self.deserialize, path=self.path, serialize=self.serialize, version=self.version,
            ),
        ).to_created_t(f=f)
