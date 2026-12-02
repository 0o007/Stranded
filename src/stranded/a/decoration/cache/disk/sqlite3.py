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

from .... import F
from ... import subordinator


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3Cached[**P, R]:
    r: R

    async def __call__(self) -> R:
        return self.r


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3ExcepterCreated[**P, R]:
    async def __call__(self, *, base_exception: BaseException) -> bool:
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ACacheDiskSqlite3ReturnerCreated[**P, R]:
    wrapper_created: _ACacheDiskSqlite3WrapperCreated[P, R]
    key: str

    async def __call__(self, *, r: R) -> None:
        serialized = self.wrapper_created.serialize(r)
        assert self.wrapper_created.deserialize(serialized) == r, (
            'Return value must be deserializable from its serialized form.'
        )
        with self.wrapper_created.lock:
            self.wrapper_created.connection.execute(
                f'INSERT OR REPLACE INTO `{self.wrapper_created.table_name}` (key, r) VALUES (?, ?)',
                (self.key, serialized),
            )


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True, weakref_slot=True)
class _ACacheDiskSqlite3WrapperCreated[**P, R]:
    bound_signature: inspect.Signature
    connection: sqlite3.Connection
    deserialize: typing.Callable[[str], object]
    instance: object = None
    lock: threading.Lock
    serialize: typing.Callable[[object], str]
    signature: inspect.Signature
    table_name: str

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_ACacheDiskSqlite3ExcepterCreated[P, R], _ACacheDiskSqlite3ReturnerCreated[P, R]] | _ACacheDiskSqlite3Cached[P, R]:
        (bound_arguments := self.signature.bind(*p_args, **p_kwargs)).apply_defaults()
        args = typing.cast(tuple[object, ...], bound_arguments.args)
        kwargs = typing.cast(dict[str, object], bound_arguments.kwargs)
        key = repr((self.instance, args, tuple(sorted(kwargs.items()))))
        with self.lock:
            row = typing.cast(
                tuple[str] | None,
                self.connection.execute(f'SELECT r FROM `{self.table_name}` WHERE key = ?', (key,)).fetchone(),
            )
        if row is not None:
            return _ACacheDiskSqlite3Cached(typing.cast(R, self.deserialize(row[0])))
        return _ACacheDiskSqlite3ExcepterCreated(), _ACacheDiskSqlite3ReturnerCreated(self, key)

    def __get__(self, instance: object, owner: type[object] | None = None) -> _ACacheDiskSqlite3WrapperCreated[P, R]:
        return dataclasses.replace(self, instance=instance, signature=self.bound_signature)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ACacheDiskSqlite3WrapperCreating:
    deserialize: typing.Callable[[str], object]
    path: pathlib.Path
    serialize: typing.Callable[[object], str]
    version: str

    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _ACacheDiskSqlite3WrapperCreated[P_, R_]:
        table_name = f'{f.__module__}.{f.__qualname__}.{self.version}'
        connection = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        connection.execute(
            f'CREATE TABLE IF NOT EXISTS `{table_name}` (key TEXT PRIMARY KEY NOT NULL UNIQUE, r TEXT NOT NULL)',
        )
        signature = inspect.signature(f, annotation_format=annotationlib.Format.FORWARDREF)
        wrapper_created: _ACacheDiskSqlite3WrapperCreated[P_, R_] = _ACacheDiskSqlite3WrapperCreated(
            bound_signature=signature.replace(parameters=tuple(signature.parameters.values())[1:]),
            connection=connection,
            deserialize=self.deserialize,
            lock=threading.Lock(),
            serialize=self.serialize,
            signature=signature,
            table_name=table_name,
        )
        weakref.finalize(wrapper_created, connection.close)
        return wrapper_created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    deserialize: typing.Callable[[str], object] = ast.literal_eval
    path: pathlib.Path = pathlib.Path.home() / '.cache' / 'stranded' / 'sqlite3' / 'db'
    serialize: typing.Callable[[object], str] = repr
    version: str = '0.0.0'

    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(
            wrapper_creating_t=_ACacheDiskSqlite3WrapperCreating(
                deserialize=self.deserialize, path=self.path, serialize=self.serialize, version=self.version,
            ),
        ).to_created_t(f=f)
