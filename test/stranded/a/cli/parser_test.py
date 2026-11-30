import enum
import inspect
import shlex
import textwrap
import typing

import pytest

from stranded.a.cli import annotation, parameter, parser, signature
from stranded.a.decoration import log


@pytest.mark.asyncio
async def test_union_preserves_order() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    @parser.T()
    async def bar(b: int) -> dict[str, int]: return {'b': b}

    @parser.T()
    async def baz(c: typing.Annotated[int, "A c to set"]) -> dict[str, int]: return {'c': c}

    assert (foo | bar | baz).fs_tuple == (*foo.fs_tuple, *bar.fs_tuple, *baz.fs_tuple)


@pytest.mark.asyncio
async def test_creates_signature() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    @parser.T()
    async def bar(b: int) -> dict[str, int]: return {'b': b}

    baz = foo | bar

    for command_t in (foo, bar, baz):
        (parameter,) = inspect.signature(command_t).parameters.values()
        assert parameter.name == 'argv'
        assert parameter.kind is parameter.VAR_POSITIONAL
        assert typing.cast(object, parameter.annotation) is str


@pytest.mark.asyncio
async def test_merged_merges_signatures() -> None:

    @parser.T()
    async def foo(
        a: int,
        b: int = 0,
        /,
        c: int = 1,
        *args: int,
        d: int,
        e: int = 2,
        **kwargs: int,
    ) -> dict[str, int]: return {}

    @parser.T()
    async def bar(
        f: int,
        /,
        g: int,
        h: int = 3,
        *args: int,
        i: int,
        j: int = 4,
        **kwargs: int,
    ) -> dict[str, int]: return {}

    int_annotation_t = annotation.T(t=int)

    assert (foo | bar).to_signature_t() == signature.T(
        parameter_ts_tuple=(
            parameter.T(annotation_t=int_annotation_t, kind='required_positional', name='a'),
            parameter.T(annotation_t=int_annotation_t, kind='optional_positional', name='b', default=0),
            parameter.T(annotation_t=int_annotation_t, kind='optional_keyword', name='c', default=1),
            parameter.T(annotation_t=int_annotation_t, kind='required_keyword', name='d'),
            parameter.T(annotation_t=int_annotation_t, kind='optional_keyword', name='e', default=2),
            parameter.T(annotation_t=int_annotation_t, kind='required_positional', name='f'),
            parameter.T(annotation_t=int_annotation_t, kind='required_positional', name='g'),
            parameter.T(annotation_t=int_annotation_t, kind='optional_keyword', name='h', default=3),
            parameter.T(annotation_t=int_annotation_t, kind='variadic_positional', name='args'),
            parameter.T(annotation_t=int_annotation_t, kind='required_keyword', name='i'),
            parameter.T(annotation_t=int_annotation_t, kind='optional_keyword', name='j', default=4),
            parameter.T(annotation_t=int_annotation_t, kind='variadic_keyword', name='kwargs'),
        ),
        return_annotation_t=annotation.T(t=dict[str, int]),
    )


@pytest.mark.asyncio
async def test_merged_requires_matching_annotations() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, object]: return {'a': a}

    @parser.T()
    async def bar(a: float) -> dict[str, object]: return {'a': a}

    @parser.T()
    async def baz(a: typing.Annotated[int, "An a to set"]) -> dict[str, object]: return {'a': a}

    @parser.T()
    async def qux(*, a: int) -> dict[str, object]: return {'a': a}

    _ = (foo | foo).to_signature_t()
    _ = (bar | bar).to_signature_t()
    _ = (baz | baz).to_signature_t()
    _ = (qux | qux).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (foo | bar).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (foo | baz).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (foo | qux).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (bar | baz).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (bar | qux).to_signature_t()

    with pytest.raises(AssertionError):
        _ = (baz | qux).to_signature_t()


@pytest.mark.asyncio
async def test_signature_to_short_str() -> None:

    @parser.T()
    async def foo(
        a: int,
        b: int = 0,
        /,
        c: int = 1,
        *,
        d: int,
        e: int = 2,
    ) -> dict[str, int]: return {}

    @parser.T()
    async def bar(
        f: int,
        /,
        g: int,
        h: int = 3,
        *,
        i: int,
        j: int = 4,
    ) -> dict[str, int]: return {}

    assert (foo | bar).to_signature_t().to_short_str() == (
        '--d <d> --i <i> [--c <c(1)>] [--e <e(2)>] [--h <h(3)>] [--j <j(4)>] <a> <f> <g> [<b(0)>]'
    )


@pytest.mark.asyncio
async def test_signature_to_short_str_prints_flags_and_variadics() -> None:

    @parser.T()
    async def foo(*args: int, h: bool = False, **kwargs: int) -> None: ...

    assert foo.to_signature_t().to_short_str() == '[-h] [--kwargs <kwargs>]... [<args>]...'


@pytest.mark.asyncio
async def test_signature_to_long_str() -> None:

    @parser.T()
    async def foo(
        a: typing.Annotated[int, 'Sets a.'],
        b: typing.Annotated[int, 'Sets b.'] = 0,
        /,
        c: typing.Annotated[int, 'Sets c.'] = 1,
        *,
        d: typing.Annotated[int, 'Sets d.'],
        e: typing.Annotated[int, 'Sets e.'] = 2,
    ) -> typing.Annotated[dict[str, int], 'Returns foo.']: return {}

    @parser.T()
    async def bar(
        f: typing.Annotated[int, 'Sets f.'],
        /,
        g: typing.Annotated[int, 'Sets g.'],
        h: typing.Annotated[int, 'Sets h.'] = 3,
        *,
        i: typing.Annotated[int, 'Sets i.'],
        j: typing.Annotated[int, 'Sets j.'] = 4,
    ) -> typing.Annotated[dict[str, int], 'Returns bar.']: return {}

    assert textwrap.dedent((foo | bar).to_signature_t().to_long_str()).strip() == textwrap.dedent('''
        --d <d>
            type: int
            Sets d.
        --i <i>
            type: int
            Sets i.
        [--c <c(1)>]
            type: int
            Sets c.
        [--e <e(2)>]
            type: int
            Sets e.
        [--h <h(3)>]
            type: int
            Sets h.
        [--j <j(4)>]
            type: int
            Sets j.
        <a>
            type: int
            Sets a.
        <f>
            type: int
            Sets f.
        <g>
            type: int
            Sets g.
        [<b(0)>]
            type: int
            Sets b.
        return: dict[str, int]
            Returns bar.
    ''').strip()


class Color(enum.Enum):
    red = 1
    green = 2
    blue = 3


type Level = typing.Annotated[typing.Literal['INFO', 'DEBUG', 'WARNING'], 'Log level to set.']


@pytest.mark.asyncio
async def test_signature_to_long_str_prints_choices() -> None:

    @parser.T()
    async def foo(
        *,
        level: typing.Annotated[typing.Literal['INFO', 'DEBUG', 'WARNING'], 'Log level to set.'] = 'INFO',
        color: typing.Annotated[Color, 'Sets color.'] = Color.red,
    ) -> None: ...

    assert textwrap.dedent(foo.to_signature_t().to_long_str()).strip() == textwrap.dedent('''
        [--level <level(INFO)>]
            literal: {INFO, DEBUG, WARNING}
            Log level to set.
        [--color <color(Color.red)>]
            enum: {red, green, blue}
            Sets color.
        return: None
    ''').strip()


@pytest.mark.asyncio
async def test_signature_resolves_type_aliases() -> None:

    @parser.T()
    async def foo(*, level: Level = 'INFO') -> None: ...

    @parser.T()
    async def bar(
        *,
        level: typing.Annotated[typing.Literal['INFO', 'DEBUG', 'WARNING'], 'Log level to set.'] = 'INFO',
    ) -> None: ...

    assert foo.to_signature_t() == bar.to_signature_t()


@pytest.mark.asyncio
async def test_to_long_str_prints_usage_doc_and_parameters() -> None:

    @parser.T()
    async def foo(a: typing.Annotated[int, 'Sets a.']) -> None:
        """Does foo."""

    assert foo.to_long_str() == '\n\n'.join((
        '<a>',
        'Does foo.',
        '    <a>\n        type: int\n        Sets a.\n    return: None',
    ))


@pytest.mark.asyncio
async def test_to_long_str_prints_the_doc_of_a_decorated_f() -> None:

    @parser.T()
    @log.T()
    async def foo(a: int) -> None:
        """Does foo."""

    assert foo.to_long_str().split('\n\n')[1] == 'Does foo.'


@pytest.mark.asyncio
async def test_call_parses_int() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    assert await foo(*'1'.split()) == {'a': 1}


@pytest.mark.asyncio
async def test_call_parses_negative_int() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    assert await foo(*'-1'.split()) == {'a': -1}


@pytest.mark.asyncio
async def test_call_parses_positional_containing_dashes() -> None:

    @parser.T()
    async def foo(a: str) -> dict[str, str]: return {'a': a}

    assert await foo(*'foo-bar'.split()) == {'a': 'foo-bar'}


@pytest.mark.asyncio
async def test_call_raises_for_unparseable_arg() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    with pytest.raises(RuntimeError):
        await foo(*'1 2'.split())



@pytest.mark.asyncio
async def test_call_raises_for_unconvertible_arg() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    with pytest.raises(ValueError):
        await foo(*'bar'.split())


@pytest.mark.asyncio
async def test_call_parses_keywords_and_flags() -> None:

    @parser.T()
    async def foo(a: int, b: int = 0, /, c: int = 1, *, d: int, e: bool = False, f: bool) -> dict[str, object]:
        return {'a': a, 'b': b, 'c': c, 'd': d, 'e': e, 'f': f}

    assert await foo(*'--d 4 -e -f --c 3 1 2'.split()) == {'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': True, 'f': True}
    assert await foo(*'--d 4 --f True 1'.split()) == {'a': 1, 'b': 0, 'c': 1, 'd': 4, 'e': False, 'f': True}


@pytest.mark.asyncio
async def test_call_parses_variadic_flags() -> None:

    @parser.T()
    async def foo(**kwargs: bool) -> dict[str, bool]: return kwargs

    @parser.T()
    async def bar(*args: bool) -> tuple[bool, ...]: return args

    @parser.T()
    async def baz(*args: str) -> tuple[str, ...]: return args

    @parser.T()
    async def qux(*args: int) -> tuple[int, ...]: return args

    assert await foo(*'-x -y'.split()) == {'x': True, 'y': True}
    assert await bar(*'-x -y'.split()) == (True, True)
    assert await baz(*'--b 2 3'.split()) == ('--b', '2', '3')

    with pytest.raises(ValueError):
        await qux(*'--b 2 3'.split())


@pytest.mark.asyncio
async def test_call_does_not_shift_args_into_missing_positional() -> None:

    @parser.T()
    async def foo(a: bool, /, *args: bool) -> tuple[bool, ...]: return a, *args

    with pytest.raises(TypeError):
        await foo(*'-x'.split())


@pytest.mark.asyncio
async def test_call_calls_merged_argument_parsers() -> None:

    @parser.T()
    async def foo(a: int) -> dict[str, int]: return {'a': a}

    @parser.T()
    async def bar(b: int) -> dict[str, int]: return {'b': b}

    assert await (foo | bar)(*'1 2'.split()) == {'b': 2}


@pytest.mark.asyncio
async def test_call_passes_shared_parameter_to_each() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(a: int, b: int) -> None: calls.append({'a': a, 'b': b})

    @parser.T()
    async def bar(c: int, a: int) -> None: calls.append({'c': c, 'a': a})

    await (foo | bar)(*'1 2 3'.split())

    assert calls == [
        {'a': 3, 'b': 1},
        {'c': 2, 'a': 3},
    ]


@pytest.mark.asyncio
async def test_call_parses_args() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(a: int) -> None: calls.append({'a': a})

    @parser.T()
    async def bar(*args: str) -> None: calls.append({'args': args})

    await (foo | bar)(*'1 2 --b 3.0 --c 4.0'.split())

    assert calls == [
        {'a': 1},
        {'args': ('2', '--b', '3.0', '--c', '4.0')},
    ]


@pytest.mark.asyncio
async def test_call_parses_kwargs() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(a: int) -> None: calls.append({'a': a})

    @parser.T()
    async def bar(**kwargs: int) -> None: calls.append({'kwargs': kwargs})

    await (foo | bar)(*'--b 2 --c 3 1'.split())

    assert calls == [
        {'a': 1},
        {'kwargs': {'b': 2, 'c': 3}},
    ]


@pytest.mark.asyncio
async def test_call_parses_args_and_kwargs() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(a: int) -> None: calls.append({'a': a})

    @parser.T()
    async def bar(*args: str) -> None: calls.append({'args': args})

    @parser.T()
    async def baz(**kwargs: float) -> None: calls.append({'kwargs': kwargs})

    await (foo | bar | baz)(*'--b 3.0 --c 4.0 1 2'.split())

    assert calls == [
        {'a': 1},
        {'args': ('2',)},
        {'kwargs': {'b': 3.0, 'c': 4.0}},
    ]


@pytest.mark.asyncio
async def test_args_passed_to_subcommand() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(subcommand: typing.Literal['bar', 'baz'], *args: str) -> None:
        calls.append({'subcommand': subcommand})
        match subcommand:
            case 'bar':
                await bar(*args)
            case 'baz':
                await baz(*args)

    @parser.T()
    async def bar(*args: str) -> None: calls.append({'args': args})

    @parser.T()
    async def baz(**kwargs: float) -> None: calls.append({'kwargs': kwargs})

    await foo(*'--a 3.0 --b 4.0 bar'.split())

    assert calls == [
        {'subcommand': 'bar'},
        {'args': ('--a', '3.0', '--b', '4.0')},
    ]

    calls.clear()

    await foo(*'--a 3.0 --b 4.0 baz'.split())

    assert calls == [
        {'subcommand': 'baz'},
        {'kwargs': {'a': 3.0, 'b': 4.0}},
    ]


@pytest.mark.asyncio
async def test_help_goes_to_subcommand() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def first_h_handler(*, h: typing.Annotated[bool, 'Print help and exit.'] = False) -> None:
        calls.append({'first_h_handler': h})

    @parser.T()
    async def subcommand_handler(
        subcommand: typing.Literal['foo'] = 'foo',
        /,
        *args: typing.Annotated[str, 'Subcommand args.'],
    ) -> None:
        match subcommand:
            case 'foo':
                await second_h_handler(*args)

    @parser.T()
    async def second_h_handler(*, h: typing.Annotated[bool, 'Print help and exit.'] = False) -> None:
        calls.append({'second_h_handler': h})

    await (first_h_handler | subcommand_handler)(*'-h'.split())

    assert calls == [
        {'first_h_handler': True},
        {'second_h_handler': False},
    ]

    calls.clear()

    await (first_h_handler | subcommand_handler)(*'foo -h'.split())

    assert calls == [
        {'first_h_handler': False},
        {'second_h_handler': True},
    ]


@pytest.mark.asyncio
async def test_dict_is_parsed() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(a: dict[int, str]) -> None: calls.append({'a': a})

    await foo(*shlex.split(r'''"{1: 'foo'}"'''))

    assert calls == [{'a': {1: 'foo'}}]


@pytest.mark.asyncio
async def test_required_subcommand_does_not_fail_earlier_parsers() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def h_handler(*, h: typing.Annotated[bool, 'Print help and exit.'] = False) -> None:
        calls.append({'h': h})

    @parser.T()
    async def subcommand_handler(subcommand: typing.Annotated[typing.Literal['foo'], 'Subcommand'], /) -> None:
        calls.append({'subcommand': subcommand})

    with pytest.raises(TypeError):
        await (h_handler | subcommand_handler)(*'-h'.split())

    assert calls == [
        {'h': True},
    ]


@pytest.mark.asyncio
async def test_resolves_unresolved_type_hints() -> None:

    calls: list[dict[str, object]] = []

    @parser.T()
    async def foo(*, a: "typing.Annotated[bool, 'Print help and exit.']" = False) -> None:
        calls.append({'a': a})

    await foo(*'-a'.split())

    assert calls == [
        {'a': True},
    ]
