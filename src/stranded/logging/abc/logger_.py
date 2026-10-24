from __future__ import annotations

import abc
import dataclasses
import inspect
import logging
import typing

from ...builtins import exception_


Level = typing.Literal['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG', 'NOTSET']


class Exception(exception_.Exception): ...  # noqa


@typing.runtime_checkable
class Composee[**PT, RT](composer_.Composee[PT, RT], typing.Protocol): ...


P = composer_.P
Raise = composer_.Raise
Return = composer_.Return
Stop = composer_.Stop


@dataclasses.dataclass(frozen=True, kw_only=True)
class Connect[**PT, RT](composer_.Connect[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Exit[**PT, RT](composer_.Exit[PT, RT], abc.ABC):
    bound_arguments: inspect.BoundArguments

    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        match value:
            case Raise() as raise_:
                logging.getLogger(f'{self.enter.composee.__module__}.{self.enter.composee.__name__}').log(
                    logging.getLevelNamesMapping()[self.enter.composer.exception_level],  # type: ignore[attr-defined]
                    '%s :: %s !! %s',
                    inspect.signature(self.enter.composee),
                    self.bound_arguments.arguments,
                    raise_.exc_val,
                )
            case Return(r=r):
                level = (
                    self.enter.composer.none_level  # type: ignore[attr-defined]
                    if r is None
                    else self.enter.composer.return_level  # type: ignore[attr-defined]
                )
                logging.getLogger(f'{self.enter.composee.__module__}.{self.enter.composee.__name__}').log(
                    logging.getLevelNamesMapping()[level],
                    '%s :: %s -> %s',
                    inspect.signature(self.enter.composee),
                    self.bound_arguments.arguments,
                    r,
                )

        return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Enter[**PT, RT](composer_.Enter[PT, RT], abc.ABC):
    def __call__(self, value: composer_.ValueT[PT, RT], /) -> composer_.StackT:
        match value:
            case P() as p_:
                bound_arguments = inspect.signature(self.composee).bind(*p_.args, **p_.kwargs)

                logging.getLogger(f'{self.composee.__module__}.{self.composee.__name__}').log(
                    logging.getLevelNamesMapping()[self.composer.call_level],  # type: ignore[attr-defined]
                    '%s',
                    bound_arguments,
                )

                return self.composer.Exit(enter=self, bound_arguments=bound_arguments), self.composee,  # type: ignore[call-arg]
            case _:
                return ()


@dataclasses.dataclass(frozen=True, kw_only=True)
class Composed[**PT, RT](composer_.Composed[PT, RT], abc.ABC): ...


@dataclasses.dataclass(frozen=True, kw_only=True)
class Logger[**PT, RT](composer_.Composing[PT, RT], abc.ABC):
    call_level: Level = 'DEBUG'
    exception_level: Level = 'ERROR'
    none_level: Level = 'WARNING'
    return_level: Level = 'INFO'

    Level: typing.ClassVar[type[Level]] = Level  # type: ignore[assignment, valid-type]


Composer = Logger
