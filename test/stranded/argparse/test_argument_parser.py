import builtins
import enum
import inspect
import logging
import shlex
import sys
import textwrap
import typing

import pytest

from stranded.argparse.argument_parser_ import ArgumentParser

logger = logging.getLogger(__name__)
logger.addHandler(logging.StreamHandler(sys.stdout))
logger.setLevel(logging.INFO)


def test_union_preserves_order() -> None:

    @ArgumentParser()
    def foo(a: int) -> dict[str, int]: return locals()

    @ArgumentParser()
    def bar(b: int) -> dict[str, int]: return locals()

    @ArgumentParser()
    def baz(c: typing.Annotated[int, "A c to set"]) -> dict[str, int]: return locals()

    assert (foo | bar | baz).composeds == (foo, bar, baz)  # type: ignore[operator]


def test_creates_signature() -> None:

    @ArgumentParser()
    def foo(a: int) -> dict[str, int]:
        return locals()

    @ArgumentParser()
    def bar(b: int) -> dict[str, int]:
        return locals()

    baz = foo | bar  # type: ignore[operator]

    for argument_parser in (foo, bar, baz):
        assert inspect.signature(argument_parser).parameters == {
            'argv': inspect.Parameter('argv', inspect.Parameter.VAR_POSITIONAL, annotation=str),
        }


def test_merged_merges_signatures() -> None:

    @ArgumentParser()
    def foo(
        a: int,
        b: int = 0,
        /,
        c: int = 1,
        *args: int,
        d: int,
        e: int = 2,
        **kwargs: int,
    ) -> dict[str, int]: return locals()

    @ArgumentParser()
    def bar(
        f: int,
        /,
        g: int,
        h: int = 3,
        *args: int,
        i: int,
        j: int = 4,
        **kwargs: int,
    ) -> dict[str, int]: return locals()

    assert (foo | bar).to_signature() == ArgumentParser.Signature(  # type: ignore[operator]
        required_positional_parameter_by_name={
            'a_single': ArgumentParser.Signature.RequiredPositionalParameter(name='a_single', t=int),
            'f': ArgumentParser.Signature.RequiredPositionalParameter(name='f', t=int),
            'g': ArgumentParser.Signature.RequiredPositionalParameter(name='g', t=int),
        },
        optional_positional_parameter_by_name={
            'b': ArgumentParser.Signature.OptionalPositionalParameter(name='b', t=int, default=0),
        },
        required_keyword_parameter_by_name={
            'd': ArgumentParser.Signature.RequiredKeywordParameter(name='d', t=int),
            'i': ArgumentParser.Signature.RequiredKeywordParameter(name='i', t=int),
        },
        optional_keyword_parameter_by_name={
            'c': ArgumentParser.Signature.OptionalKeywordParameter(name='c', t=int, default=1),
            'e': ArgumentParser.Signature.OptionalKeywordParameter(name='e', t=int, default=2),
            'h': ArgumentParser.Signature.OptionalKeywordParameter(name='h', t=int, default=3),
            'j': ArgumentParser.Signature.OptionalKeywordParameter(name='j', t=int, default=4),

        },
        variadic_positional_parameter=ArgumentParser.Signature.VariadicPositionalParameter(name='args', t=int),
        variadic_keyword_parameter=ArgumentParser.Signature.VariadicKeywordParameter(name='kwargs', t=int),
        return_annotation=ArgumentParser.Signature.ReturnAnnotation(t=dict[str, int]),
    )


def test_merged_requires_matching_annotations() -> None:
    @ArgumentParser()
    def foo(a: int) -> dict[str, object]:
        return locals()

    @ArgumentParser()
    def bar(a: float) -> dict[str, object]:
        return locals()

    @ArgumentParser()
    def baz(a: typing.Annotated[int, "An a_single to set"]) -> dict[str, object]:
        return locals()

    @ArgumentParser()
    def qux(*, a: int) -> dict[str, object]:
        return locals()

    _ = (foo | foo).to_signature()  # type: ignore[operator]
    _ = (bar | bar).to_signature()  # type: ignore[operator]
    _ = (baz | baz).to_signature()  # type: ignore[operator]
    _ = (qux | qux).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (foo | bar).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (foo | baz).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (foo | qux).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (bar | baz).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (bar | qux).to_signature()  # type: ignore[operator]

    with pytest.raises(AssertionError):
        _ = (baz | qux).to_signature()  # type: ignore[operator]


def test_signature_to_short_str() -> None:

    @ArgumentParser()
    def foo(
        a: int,
        b: int = 0,
        /,
        c: int = 1,
        *,
        d: int,
        e: int = 2,
    ) -> dict[str, int]: return locals()

    @ArgumentParser()
    def bar(
        f: int,
        /,
        g: int,
        h: int = 3,
        *,
        i: int,
        j: int = 4,
    ) -> dict[str, int]: return locals()

    assert (foo | bar).to_signature().to_short_str() == (  # type: ignore[operator]
        '--d <d> --i <i> [--c <c(1)>] [--e <e(2)>] [--h <h(3)>] [--j <j(4)>] <a_single> <f> <g> [<b(0)>]'
    )


def test_signature_to_long_str() -> None:

    @ArgumentParser()
    def foo(
        a: typing.Annotated[int, 'Sets a_single.'],
        b: typing.Annotated[int, 'Sets b.'] = 0,
        /,
        c: typing.Annotated[int, 'Sets c.'] = 1,
        *,
        d: typing.Annotated[int, 'Sets d.'],
        e: typing.Annotated[int, 'Sets e.'] = 2,
    ) -> typing.Annotated[dict[str, int], 'Returns foo.']: return locals()

    @ArgumentParser()
    def bar(
        f: typing.Annotated[int, 'Sets f.'],
        /,
        g: typing.Annotated[int, 'Sets g.'],
        h: typing.Annotated[int, 'Sets h.'] = 3,
        *,
        i: typing.Annotated[int, 'Sets i.'],
        j: typing.Annotated[int, 'Sets j.'] = 4,
    ) -> typing.Annotated[dict[str, int], 'Returns bar.']: return locals()

    foo_bar = foo | bar  # type: ignore[operator]
    assert textwrap.dedent(foo_bar.to_signature().to_long_str()).strip() == textwrap.dedent('''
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
        <a_single>
            type: int
            Sets a_single.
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


def test_signature_to_long_str_prints_choices() -> None:

    class Color(enum.Enum):
        red = 1
        green = 2
        blue = 3

    @ArgumentParser()
    def foo(
        *,
        level: typing.Annotated[typing.Literal['INFO', 'DEBUG', 'WARNING'], 'Log level to set.'] = 'INFO',
        color: typing.Annotated[Color, 'Sets color.'] = Color.red,
    ) -> None: ...

    long_str = foo.to_signature().to_long_str()  # type: ignore[attr-defined]
    assert textwrap.dedent(long_str).strip() == textwrap.dedent('''
        [--level <level(INFO)>]
            literal: {INFO, DEBUG, WARNING}
            Log level to set.
        [--color <color(Color.red)>]
            enum: {red, green, blue}
            Sets color.
        return: None
    ''').strip()


def test_call_parses_int() -> None:

    @ArgumentParser()
    def foo(a: int) -> dict[str, int]: return locals()

    assert foo(*'1'.split()) == {'a_single': 1}  # type: ignore[arg-type]


def test_call_calls_merged_argument_parsers() -> None:

    @ArgumentParser()
    def foo(a: int) -> dict[str, int]: return locals()

    @ArgumentParser()
    def bar(b: int) -> dict[str, int]: return locals()

    assert (foo | bar)(*'1 2'.split()) == {'b': 2}  # type: ignore[operator]


def test_call_parses_args() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(a: int) -> None: calls.append({'a_single': a})

    @ArgumentParser()
    def bar(*args: str) -> None: calls.append({'args': args})

    (foo | bar)(*'1 2 --b 3.0 --c 4.0'.split())  # type: ignore[operator]

    assert calls == [
        {'a_single': 1},
        {'args': ('2', '--b', '3.0', '--c', '4.0')},
    ]


def test_call_parses_kwargs() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(a: int) -> None: calls.append({'a_single': a})

    @ArgumentParser()
    def bar(**kwargs: int) -> None: calls.append({'kwargs': kwargs})

    (foo | bar)(*'--b 2 --c 3 1'.split())  # type: ignore[operator]

    assert calls == [
        {'a_single': 1},
        {'kwargs': {'b': 2, 'c': 3}},
    ]


def test_call_parses_args_and_kwargs() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(a: int) -> None: calls.append({'a_single': a})

    @ArgumentParser()
    def bar(*args: str) -> None: calls.append({'args': args})

    @ArgumentParser()
    def baz(**kwargs: float) -> None: calls.append({'kwargs': kwargs})

    (foo | bar | baz)(*'--b 3.0 --c 4.0 1 2'.split())  # type: ignore[operator]

    assert calls == [
        {'a_single': 1},
        {'args': ('2',)},
        {'kwargs': {'b': 3.0, 'c': 4.0}},
    ]


def test_args_passed_to_subcommand() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(subcommand: typing.Literal['bar', 'baz'], *args: str) -> None:
        calls.append({'subcommand': subcommand})
        match subcommand:
            case 'bar':
                bar(*args)
            case 'baz':
                baz(*args)

    @ArgumentParser()
    def bar(*args: str) -> None: calls.append({'args': args})

    @ArgumentParser()
    def baz(**kwargs: float) -> None: calls.append({'kwargs': kwargs})

    foo(*'--a_single 3.0 --b 4.0 bar'.split())  # type: ignore[arg-type]

    assert calls == [
        {'subcommand': 'bar'},
        {'args': ('--a_single', '3.0', '--b', '4.0')},
    ]

    calls = []

    foo(*'--a_single 3.0 --b 4.0 baz'.split())  # type: ignore[arg-type]

    assert calls == [
        {'subcommand': 'baz'},
        {'kwargs': {'a_single': 3.0, 'b': 4.0}},
    ]


def test_help_goes_to_subcommand() -> None:
    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def first_h_handler(
        *,
        h: typing.Annotated[bool, 'Print help and exit.'] = False,
    ) -> None:
        calls.append({'first_h_handler': h})

    @ArgumentParser()
    def subcommand_handler(
        subcommand: typing.Literal['foo'] = 'foo',  # type: ignore[assignment]
        /,
        *args: typing.Annotated[str, 'Subcommand args.']
    ) -> None:
        match subcommand:
            case 'foo':
                second_h_handler(*args)


    @ArgumentParser()
    def second_h_handler(*, h: typing.Annotated[bool, 'Print help and exit.'] = False) -> None:
        calls.append({'second_h_handler': h})

    # A bare `-h` is handled by the first parser; the subcommand stays unset.
    (first_h_handler | subcommand_handler)(*'-h'.split())  # type: ignore[operator]

    assert calls == [
        {'first_h_handler': True},
        {'second_h_handler': False},
    ]

    calls = []

    # `foo -h` routes through the dispatcher, which forwards `-h` to the second parser.
    (first_h_handler | subcommand_handler)(*'foo -h'.split())  # type: ignore[operator]

    assert calls == [
        {'first_h_handler': False},
        {'second_h_handler': True},
    ]


@pytest.mark.asyncio
async def test_asyncio_runs_threading() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(a: int) -> None: calls.append({'a_single': a})

    @ArgumentParser()
    async def bar(b: int) -> None: calls.append({'b': b})

    await (foo | bar)(*'1 2'.split())  # type: ignore[operator]

    assert calls == [
        {'a_single': 1},
        {'b': 2},
    ]


def test_threading_runs_asyncio() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    async def foo(a: int) -> None: calls.append({'a_single': a})

    @ArgumentParser()
    def bar(b: int) -> None: calls.append({'b': b})

    (foo | bar)(*'1 2'.split())  # type: ignore[operator]

    assert calls == [
        {'a_single': 1},
        {'b': 2},
    ]


def test_dict_is_parsed() -> None:
    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(a: dict[int, str]) -> None: calls.append({'a_single': a})

    foo(*shlex.split(r'''"{1: 'foo'}"'''))  # type: ignore[arg-type]

    assert calls == [{'a_single': {1: 'foo'}}]


def test_required_subcommand_does_not_fail_earlier_parsers() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    async def h_handler(
        *,
        h: typing.Annotated[bool, 'Print help and exit.'] = False,
    ) -> None:
        calls.append({'h': h})

    @ArgumentParser()
    def subcommand_handler(
        subcommand: typing.Annotated[typing.Literal['foo'], 'Subcommand'],
        /,
    ) -> None:
        calls.append({'subcommand': subcommand})

    with pytest.raises(TypeError):
        (h_handler | subcommand_handler)(*'-h'.split())  # type: ignore[operator]

    assert calls == [
        {'h': True},
    ]


def test_resolves_unresolved_type_hints() -> None:

    calls: list[dict[str, object]] = []

    @ArgumentParser()
    def foo(
        *,
        a: "typing.Annotated[bool, 'Print help and exit.']" = False,
    ) -> None:
        calls.append({'a_single': a})

    foo(*'-a_single'.split())

    assert calls == [
        {'a_single': True},
    ]


if __name__ == '__main__':
    pytest.main()
