__all__ = ['T']

import ast
import builtins
import collections
import dataclasses
import enum
import types
import typing


class _Constructor(typing.Protocol):
    def __call__(self, *args: object) -> object: ...


class _MismatchError(Exception): ...


def _is_dict(value: object) -> typing.TypeIs[dict[object, object]]:
    return isinstance(value, dict)


def _is_enum_type(t: object) -> typing.TypeIs[type[enum.Enum]]:
    return isinstance(t, typing.cast(type[object], enum.EnumType))


def _is_list(value: object) -> typing.TypeIs[list[object]]:
    return isinstance(value, list)


def _is_set(value: object) -> typing.TypeIs[collections.abc.Set[object]]:
    return isinstance(value, (set, frozenset))


def _is_tuple(value: object) -> typing.TypeIs[tuple[object, ...]]:
    return isinstance(value, tuple)


def _convert_using_type(t: object, value: object) -> object:
    match t:
        case None | types.NoneType:
            if value is not None:
                raise _MismatchError(f'expected `None`, got `{value}`.')
            return None
        case builtins.bool | builtins.int | builtins.float | builtins.str:
            if not isinstance(value, t):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return value
        case t if _is_enum_type(t):
            if not isinstance(value, str) or value not in t.__members__:
                raise _MismatchError(f'expected one of `{list(t.__members__)}`, got `{value}`.')
            return t.__members__[value]
        case t:
            return typing.cast(_Constructor, t)(value)


def _convert(t: object, value: object) -> object:
    if isinstance(t, typing.cast(type[object], typing.TypeAliasType)):
        return _convert(typing.cast(object, getattr(t, '__value__')), value)
    match typing.cast(object, typing.get_origin(t)), typing.cast(tuple[object, ...], typing.get_args(t)):
        case None, _:
            return _convert_using_type(t, value)

        case builtins.dict, (key_t, value_t):
            if not _is_dict(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return {_convert(key_t, key): _convert(value_t, value_) for key, value_ in value.items()}

        case builtins.frozenset, (t_,):
            if not _is_set(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return frozenset(_convert(t_, value_) for value_ in value)

        case builtins.list, (t_,):
            if not _is_list(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return [_convert(t_, value_) for value_ in value]

        case builtins.set, (t_,):
            if not _is_set(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return {_convert(t_, value_) for value_ in value}

        case builtins.tuple, (t_, builtins.Ellipsis):
            if not _is_tuple(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return tuple(_convert(t_, value_) for value_ in value)
        case builtins.tuple, ts_tuple:
            if not _is_tuple(value) or len(value) != len(ts_tuple):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return tuple(_convert(t_, value_) for t_, value_ in zip(ts_tuple, value))

        case types.UnionType, ts_tuple:
            if type(value) not in ts_tuple:
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return value
        case typing.Literal, values_tuple:
            if value not in values_tuple:
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return value

        case origin, (t_,):
            return typing.cast(_Constructor, origin)(_convert(t_, value))
        case origin, ts_tuple:
            if not _is_tuple(value):
                raise _MismatchError(f'expected `{t}`, got `{value}`.')
            return typing.cast(_Constructor, origin)(*(_convert(t_, value_) for t_, value_ in zip(ts_tuple, value)))


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    t: object

    def __call__(self, arg: str, /) -> object:
        value: object = arg
        if self.t is not str:
            try:
                value = typing.cast(object, ast.literal_eval(arg))
            except (SyntaxError, ValueError):
                pass

        try:
            return _convert(self.t, value)
        except _MismatchError as mismatch_error:
            raise ValueError(f'Could not convert arg={value!r} to t={self.t}.') from mismatch_error
