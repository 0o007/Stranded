import dataclasses
import enum
import types
import typing

import pytest

from stranded.a.cli import convert


type EmptyTuple = tuple[()]
type IntFloatStrTuple = tuple[int, float, str]


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (None, 'None', None),
        (types.NoneType, 'None', None),
        (bool, 'False', False),
        (bool, 'True', True),
        (int, '1', 1),
        (int, '-1', -1),
        (float, '0.0', 0.0),
        (float, '3.14', 3.14),
        (str, 'foo', 'foo'),
    ),
)
def test_convert_primitive_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (dict[str, int], '{"foo": 1}', {"foo": 1}),
        (dict[str, dict[int, bool]], '{"foo": {42: False}}', {"foo": {42: False}}),
        (frozenset[str], '{"foo", "bar", "baz"}', frozenset({'foo', 'bar', 'baz'})),
        (list[str], '["foo", "bar", "baz"]', ["foo", "bar", "baz"]),
        (set[str], '{"foo", "bar", "baz"}', {"foo", "bar", "baz"}),
        (EmptyTuple, '()', ()),
        (tuple[int], '(42,)', (42,)),
        (IntFloatStrTuple, '(42, 3.14, "foobar")', (42, 3.14, "foobar")),
        (tuple[int, ...], '()', ()),
        (tuple[int, ...], '(1, 2, 3, 4)', (1, 2, 3, 4)),
    ),
)
def test_convert_type_alias_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


class FooEnum(enum.Enum):
    foo = 1
    bar = 2
    baz = 3


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (FooEnum, 'foo', FooEnum.foo),
        (FooEnum, 'bar', FooEnum.bar),
        (FooEnum, 'baz', FooEnum.baz),
    ),
)
def test_convert_enum_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (typing.cast(object, int | str | float), '42', 42),
        (typing.cast(object, int | str | float), '"foo"', 'foo'),
        (typing.cast(object, int | str | float), '3.14', 3.14),
        (typing.Union[int, str, float], '42', 42),
        (typing.Union[int, str, float], '"foo"', 'foo'),
        (typing.Union[int, str, float], '3.14', 3.14),
    ),
)
def test_convert_union_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (typing.Literal['foo', 'bar'], 'foo', 'foo'),
        (typing.Literal[1, 2], '2', 2),
    ),
)
def test_convert_literal_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@dataclasses.dataclass(frozen=True)
class CustomType[A]:
    a: A


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (CustomType, '42', CustomType(42)),
        (CustomType, '"foo"', CustomType('foo')),
        (CustomType, '3.14', CustomType(3.14)),
        (CustomType[int], '42', CustomType(42)),
        (CustomType[str], '"foo"', CustomType('foo')),
        (CustomType[float], '3.14', CustomType(3.14)),
    ),
)
def test_convert_custom_type_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@dataclasses.dataclass(frozen=True)
class ComplexCustomType[A, B, C]:
    a: A
    b: B
    c: C


@pytest.mark.parametrize(
    't,arg,expect',
    (
        (ComplexCustomType[int, float, str], '42, 3.14, "foo"', ComplexCustomType(42, 3.14, 'foo')),
        (
            ComplexCustomType[str, CustomType[str], CustomType[FooEnum]],
            '"foo", "foo", "foo"',
            ComplexCustomType("foo", CustomType("foo"), CustomType(FooEnum.foo)),
        ),
    ),
)
def test_convert_complex_custom_type_succeeds(t: object, arg: str, expect: object) -> None:
    assert convert.T(t=t)(arg) == expect


@pytest.mark.parametrize(
    't,arg',
    (
        (None, '1'),
        (int, '3.14'),
        (int, 'foo'),
        (FooEnum, 'qux'),
        (dict[str, int], '{"foo": "bar"}'),
        (list[int], '(1, 2)'),
        (list[int], '["foo"]'),
        (set[int], '[1, 2]'),
        (frozenset[int], '[1, 2]'),
        (tuple[int, ...], '[1, 2]'),
        (ComplexCustomType[int, float, str], '42'),
        (IntFloatStrTuple, '(1, 2.0)'),
        (int | str, '3.14'),
        (typing.Literal['foo', 'bar'], 'baz'),
    ),
)
def test_convert_mismatch_raises_value_error(t: object, arg: str) -> None:
    with pytest.raises(ValueError):
        convert.T(t=t)(arg)
