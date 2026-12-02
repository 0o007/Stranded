__all__ = ['T']

import annotationlib
import dataclasses
import inspect
import logging
import types
import typing

from .. import F
from . import subordinator


type _Level = typing.Literal['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG', 'NOTSET']

_level_by_name: frozendict[str, int] = frozendict(logging.getLevelNamesMapping())


def _call_level(*args: object, **kwargs: object) -> _Level:
    return 'DEBUG'


def _except_level(base_exception: BaseException) -> _Level:
    return 'ERROR' if isinstance(base_exception, Exception) else 'DEBUG'


def _return_level(r: object) -> _Level:
    return 'WARNING' if r is None else 'INFO'


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ALogExcepterCreated[**P, R]:
    arguments: dict[str, object]
    except_level: typing.Callable[[BaseException], _Level]
    logger: logging.Logger
    signature: inspect.Signature

    async def __call__(self, *, base_exception: BaseException) -> bool:
        level = _level_by_name[self.except_level(base_exception)]
        self.logger.log(level, '%s :: %s !! %s', self.signature, self.arguments, base_exception)
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ALogReturnerCreated[**P, R]:
    arguments: dict[str, object]
    logger: logging.Logger
    return_level: typing.Callable[[R], _Level]
    signature: inspect.Signature

    async def __call__(self, *, r: R) -> None:
        level = _level_by_name[self.return_level(r)]
        self.logger.log(level, '%s :: %s -> %s', self.signature, self.arguments, r)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ALogWrapperCreated[**P, R]:
    bound_signature: inspect.Signature
    call_level: typing.Callable[P, _Level]
    except_level: typing.Callable[[BaseException], _Level]
    logger: logging.Logger
    return_level: typing.Callable[[R], _Level]
    signature: inspect.Signature

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_ALogExcepterCreated[P, R], _ALogReturnerCreated[P, R]]:
        bound_arguments = self.signature.bind(*p_args, **p_kwargs)
        self.logger.log(_level_by_name[self.call_level(*p_args, **p_kwargs)], '%s', bound_arguments)
        arguments = typing.cast(dict[str, object], bound_arguments.arguments)
        return (
            _ALogExcepterCreated(arguments, self.except_level, self.logger, self.signature),
            _ALogReturnerCreated(arguments, self.logger, self.return_level, self.signature),
        )

    def __get__(self, instance: object, owner: type[object] | None = None) -> _ALogWrapperCreated[P, R]:
        return dataclasses.replace(
            self,
            call_level=typing.cast(typing.Callable[P, _Level], types.MethodType(self.call_level, instance)),
            signature=self.bound_signature,
        )


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ALogWrapperCreating[**P, R]:
    call_level: typing.Callable[P, _Level]
    except_level: typing.Callable[[BaseException], _Level]
    return_level: typing.Callable[[R], _Level]

    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _ALogWrapperCreated[P_, R_]:
        signature = inspect.signature(f, annotation_format=annotationlib.Format.FORWARDREF)
        return _ALogWrapperCreated(
            bound_signature=signature.replace(parameters=tuple(signature.parameters.values())[1:]),
            call_level=typing.cast(typing.Callable[P_, _Level], self.call_level),
            except_level=self.except_level,
            logger=logging.getLogger(f'{f.__module__}.{f.__name__}'),
            return_level=typing.cast(typing.Callable[[R_], _Level], self.return_level),
            signature=signature,
        )


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[**P, R]:
    type Level = _Level

    call_level: typing.Callable[P, Level] = _call_level
    except_level: typing.Callable[[BaseException], Level] = _except_level
    return_level: typing.Callable[[R], Level] = _return_level

    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(
            wrapper_creating_t=_ALogWrapperCreating(
                call_level=self.call_level,
                except_level=self.except_level,
                return_level=self.return_level,
            ),
        ).to_created_t(f=f)
